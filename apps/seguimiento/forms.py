from datetime import date

from django import forms

from .models import Seguimiento


class SeguimientoForm(forms.ModelForm):
    class Meta:
        model = Seguimiento
        fields = ['fecha', 'peso_kg', 'talla_cm', 'observaciones']
        widgets = {
            'fecha': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'peso_kg': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'talla_cm': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'observaciones': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Opcional'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['fecha'].initial = date.today()
        self.fields['observaciones'].required = False

    def clean_fecha(self):
        fecha = self.cleaned_data['fecha']
        if fecha > date.today():
            raise forms.ValidationError('La fecha no puede ser futura.')
        return fecha

    def clean_peso_kg(self):
        peso = self.cleaned_data['peso_kg']
        if peso is not None and not (1 <= peso <= 300):
            raise forms.ValidationError('El peso debe estar entre 1 y 300 kg.')
        return peso

    def clean_talla_cm(self):
        talla = self.cleaned_data['talla_cm']
        if talla is not None and not (30 <= talla <= 250):
            raise forms.ValidationError('La talla debe estar entre 30 y 250 cm.')
        return talla
