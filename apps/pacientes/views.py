from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from .models import Paciente, Alergia
from .forms import PacienteForm, RepresentanteForm


@login_required
def lista_pacientes(request):
    pacientes = Paciente.objects.select_related('representante')
    return render(request, 'pacientes/lista.html', {'pacientes': pacientes})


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