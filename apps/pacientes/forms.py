from datetime import date

from django import forms

from .models import Paciente, RepresentanteLegal


class RepresentanteForm(forms.ModelForm):
    class Meta:
        model = RepresentanteLegal
        fields = ['nombre_completo', 'telefono', 'parentesco']
        widgets = {
            'nombre_completo': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'parentesco': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean_telefono(self):
        telefono = self.cleaned_data['telefono'].strip()
        digitos = telefono.replace('+', '').replace(' ', '').replace('-', '')
        if not digitos.isdigit():
            raise forms.ValidationError('El teléfono solo debe contener números.')
        if len(digitos) < 7:
            raise forms.ValidationError('El teléfono debe tener al menos 7 dígitos.')
        return telefono


class PacienteForm(forms.ModelForm):
    alergias = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ej: maní, leche (separadas por coma)',
        }),
        help_text='Opcional. Separa varias alergias con comas.',
    )

    class Meta:
        model = Paciente
        fields = [
            'nombre_completo', 'sexo', 'fecha_nacimiento', 'institucion',
            'peso_kg', 'talla_cm', 'nivel_socioeconomico', 'nivel_actividad',
        ]
        widgets = {
            'nombre_completo': forms.TextInput(attrs={'class': 'form-control'}),
            'sexo': forms.Select(attrs={'class': 'form-select'}),
            'fecha_nacimiento': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'institucion': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Colegio o fundación'}),
            'peso_kg': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'talla_cm': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'nivel_socioeconomico': forms.Select(attrs={'class': 'form-select'}),
            'nivel_actividad': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data['fecha_nacimiento']
        if fecha > date.today():
            raise forms.ValidationError('La fecha de nacimiento no puede ser futura.')
        edad = date.today().year - fecha.year
        if edad > 120:
            raise forms.ValidationError('Verifica la fecha de nacimiento: la edad no es válida.')
        return fecha

    def alergias_list(self):
        """Devuelve las alergias como lista de descripciones limpias."""
        texto = self.cleaned_data.get('alergias', '')
        return [a.strip() for a in texto.split(',') if a.strip()]
