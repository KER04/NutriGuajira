from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count

from apps.pacientes.models import Paciente
from .models import Seguimiento
from .forms import SeguimientoForm


@login_required
def seguimiento_paciente(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)

    if request.method == 'POST':
        form = SeguimientoForm(request.POST)
        if form.is_valid():
            seguimiento = form.save(commit=False)
            seguimiento.paciente = paciente
            seguimiento.save()
            messages.success(request, 'Seguimiento registrado correctamente.')
            return redirect('seguimiento_paciente', paciente_id=paciente.id)
        messages.error(request, 'Revisa los datos del seguimiento.')
    else:
        form = SeguimientoForm()

    seguimientos = Seguimiento.objects.filter(paciente=paciente).order_by('-fecha')
    consultas = paciente.consultas.order_by('fecha')

    # Línea de tiempo unificada: valoraciones + seguimientos manuales.
    puntos = []
    for c in consultas:
        puntos.append({'fecha': c.fecha.date(), 'imc': float(c.imc_calculado), 'tipo': 'Valoración'})
    for s in seguimientos:
        if s.imc is not None:
            puntos.append({'fecha': s.fecha, 'imc': s.imc, 'tipo': 'Seguimiento'})
    puntos.sort(key=lambda p: p['fecha'])

    context = {
        'paciente': paciente,
        'form': form,
        'seguimientos': seguimientos,
        'consultas': consultas,
        'fechas': [p['fecha'].strftime('%d/%m/%y') for p in puntos],
        'imcs': [p['imc'] for p in puntos],
        'imc_reciente': puntos[-1]['imc'] if puntos else None,
        'total_mediciones': len(puntos),
    }
    return render(request, 'seguimiento/seguimiento.html', context)


@login_required
def lista_seguimientos(request):
    pacientes = Paciente.objects.annotate(
        total_consultas=Count('consultas')
    ).filter(total_consultas__gt=0).order_by('-total_consultas')
    return render(request, 'seguimiento/lista.html', {'pacientes': pacientes})
