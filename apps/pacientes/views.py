from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q

from .models import Paciente, Alergia
from .forms import PacienteForm, RepresentanteForm


@login_required
def lista_pacientes(request):
    query = request.GET.get('q', '').strip()
    pacientes = Paciente.objects.select_related('representante')
    if query:
        pacientes = pacientes.filter(
            Q(nombre_completo__icontains=query) | Q(institucion__icontains=query)
        )

    paginator = Paginator(pacientes, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'pacientes/lista.html', {'page_obj': page_obj, 'query': query})


@login_required
def registrar_paciente(request):
    if request.method == 'POST':
        paciente_form = PacienteForm(request.POST, prefix='paciente')
        representante_form = RepresentanteForm(request.POST, prefix='rep')

        if paciente_form.is_valid() and representante_form.is_valid():
            representante = representante_form.save()
            paciente = paciente_form.save(commit=False)
            paciente.representante = representante
            paciente.save()

            for descripcion in paciente_form.alergias_list():
                Alergia.objects.create(paciente=paciente, descripcion=descripcion)

            messages.success(request, f'Paciente {paciente.nombre_completo} registrado correctamente.')
            return redirect('lista_pacientes')

        messages.error(request, 'Revisa los campos marcados en rojo.')
    else:
        paciente_form = PacienteForm(prefix='paciente')
        representante_form = RepresentanteForm(prefix='rep')

    return render(request, 'pacientes/registro.html', {
        'paciente_form': paciente_form,
        'representante_form': representante_form,
    })

@login_required
def detalle_paciente(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)
    return render(request, 'pacientes/detalle.html', {'paciente': paciente})


@login_required
def editar_paciente(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)

    if request.method == 'POST':
        paciente_form = PacienteForm(request.POST, prefix='paciente', instance=paciente)
        representante_form = RepresentanteForm(request.POST, prefix='rep', instance=paciente.representante)

        if paciente_form.is_valid() and representante_form.is_valid():
            representante = representante_form.save()
            paciente = paciente_form.save(commit=False)
            paciente.representante = representante
            paciente.save()

            # Reemplazar el listado de alergias
            paciente.alergias.all().delete()
            for descripcion in paciente_form.alergias_list():
                Alergia.objects.create(paciente=paciente, descripcion=descripcion)

            messages.success(request, 'Paciente actualizado correctamente.')
            return redirect('detalle_paciente', paciente_id=paciente.id)

        messages.error(request, 'Revisa los campos marcados en rojo.')
    else:
        alergias_actuales = ', '.join(paciente.alergias.values_list('descripcion', flat=True))
        paciente_form = PacienteForm(prefix='paciente', instance=paciente,
                                     initial={'alergias': alergias_actuales})
        representante_form = RepresentanteForm(prefix='rep', instance=paciente.representante)

    return render(request, 'pacientes/editar.html', {
        'paciente': paciente,
        'paciente_form': paciente_form,
        'representante_form': representante_form,
    })


@login_required
def eliminar_paciente(request, paciente_id):
    paciente = get_object_or_404(Paciente, id=paciente_id)
    if request.method == 'POST':
        nombre = paciente.nombre_completo
        paciente.delete()
        messages.success(request, f'Paciente {nombre} eliminado.')
        return redirect('lista_pacientes')
    return render(request, 'pacientes/eliminar.html', {'paciente': paciente})