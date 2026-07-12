import io

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import HttpResponse
from django.template.loader import get_template
from apps.pacientes.models import Paciente
from apps.recomendaciones.models import Alimento, Recomendacion
from .models import Consulta
from .inferencia import evaluar_reglas, calcular_imc
from .oms import valorar_oms
from .groq_ia import generar_plan_alimentario
from django.contrib.auth.decorators import login_required


@login_required
def valorar_paciente(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)

    if request.method == 'POST':
        peso = request.POST.get('peso_kg')
        talla = request.POST.get('talla_cm')

        imc = calcular_imc(peso, talla)
        regla = evaluar_reglas(
            imc=imc,
            edad=paciente.edad,
            nivel_se=paciente.nivel_socioeconomico,
            nivel_actividad=paciente.nivel_actividad
        )

        if not regla:
            messages.error(request, 'No se encontró una regla para este paciente. Contacta al administrador.')
            return redirect('valorar_paciente', paciente_id=paciente.id)

        # Clasificación según estándar OMS (z-score IMC-para-edad-y-sexo).
        # Es el estándar médico correcto para población infantil; la regla
        # experta sigue definiendo la recomendación y los alimentos PAE.
        zscore, clasificacion_oms = valorar_oms(imc, paciente.edad_meses, paciente.sexo)

        consulta = Consulta.objects.create(
            paciente=paciente,
            peso_kg=peso,
            talla_cm=talla,
            imc_calculado=imc,
            clasificacion=regla.clasificacion,
            zscore_imc=zscore,
            clasificacion_oms=clasificacion_oms or '',
            regla_activada=regla,
            observaciones=regla.observacion
        )

        # Mantener actualizadas las medidas del paciente con la última valoración
        paciente.peso_kg = peso
        paciente.talla_cm = talla
        paciente.save(update_fields=['peso_kg', 'talla_cm'])

        # Alimentos PAE filtrando alergias
        alergias = paciente.alergias.values_list('descripcion', flat=True)
        alimentos = Alimento.objects.filter(disponible_pae=True).exclude(nombre__in=alergias)

        # Generar plan con IA (Groq): preferimos la clasificación OMS
        # (más precisa para niños) y caemos a la de la regla si no aplica.
        clasificacion_ia = clasificacion_oms or regla.clasificacion
        plan_ia = generar_plan_alimentario(paciente, clasificacion_ia, alimentos, imc=imc)

        recomendacion = Recomendacion.objects.create(
            consulta=consulta,
            grupos_alimentarios=regla.clasificacion,
            detalle=regla.observacion,
            detalle_ia=plan_ia
        )
        recomendacion.alimentos.set(alimentos)

        messages.success(request, f'Valoración completada — {regla.clasificacion}')
        return redirect('ver_recomendacion', recomendacion_id=recomendacion.id)

    return render(request, 'valoracion/valorar.html', {'paciente': paciente})

@login_required
def ver_recomendacion(request, recomendacion_id):
    recomendacion = get_object_or_404(Recomendacion, id=recomendacion_id)
    return render(request, 'valoracion/recomendacion.html', {'recomendacion': recomendacion})


@login_required
def recomendacion_pdf(request, recomendacion_id):
    recomendacion = get_object_or_404(Recomendacion, id=recomendacion_id)
    from xhtml2pdf import pisa

    html = get_template('valoracion/recomendacion_pdf.html').render({'recomendacion': recomendacion})
    buffer = io.BytesIO()
    resultado = pisa.CreatePDF(html, dest=buffer, encoding='utf-8')
    if resultado.err:
        return HttpResponse('No se pudo generar el PDF.', status=500)

    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="plan_alimentario_{recomendacion.id}.pdf"'
    return response