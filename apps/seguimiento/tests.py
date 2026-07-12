from datetime import date, timedelta

from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

from apps.pacientes.models import Paciente
from apps.valoracion.models import Consulta
from .models import Seguimiento
from .forms import SeguimientoForm


def crear_paciente():
    return Paciente.objects.create(
        nombre_completo='Niño Prueba',
        sexo='M',
        fecha_nacimiento=date(2016, 1, 1),
        peso_kg=20,
        talla_cm=110,
    )


class SeguimientoModelTests(TestCase):
    def test_imc_property(self):
        seg = Seguimiento(paciente=crear_paciente(), fecha=date.today(), peso_kg=20, talla_cm=110)
        self.assertEqual(seg.imc, 16.53)


class SeguimientoFormTests(TestCase):
    def _datos(self, **kwargs):
        datos = dict(fecha=date.today().isoformat(), peso_kg='19', talla_cm='108', observaciones='')
        datos.update(kwargs)
        return datos

    def test_form_valido(self):
        self.assertTrue(SeguimientoForm(data=self._datos()).is_valid())

    def test_fecha_futura_invalida(self):
        futura = (date.today() + timedelta(days=5)).isoformat()
        form = SeguimientoForm(data=self._datos(fecha=futura))
        self.assertFalse(form.is_valid())
        self.assertIn('fecha', form.errors)

    def test_peso_fuera_de_rango_invalido(self):
        form = SeguimientoForm(data=self._datos(peso_kg='500'))
        self.assertFalse(form.is_valid())
        self.assertIn('peso_kg', form.errors)


class SeguimientoViewTests(TestCase):
    def setUp(self):
        User.objects.create_user('nutri', password='clave-segura-123')
        self.client.login(username='nutri', password='clave-segura-123')
        self.paciente = crear_paciente()

    def test_requiere_login(self):
        self.client.logout()
        resp = self.client.get(reverse('seguimiento_paciente', args=[self.paciente.id]))
        self.assertEqual(resp.status_code, 302)

    def test_get_renderiza(self):
        resp = self.client.get(reverse('seguimiento_paciente', args=[self.paciente.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertIn('form', resp.context)

    def test_post_valido_crea_seguimiento(self):
        data = {'fecha': date.today().isoformat(), 'peso_kg': '19', 'talla_cm': '108', 'observaciones': 'control'}
        resp = self.client.post(reverse('seguimiento_paciente', args=[self.paciente.id]), data)
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(self.paciente.seguimientos.count(), 1)

    def test_post_invalido_no_crea(self):
        data = {'fecha': (date.today() + timedelta(days=10)).isoformat(), 'peso_kg': '19', 'talla_cm': '108'}
        resp = self.client.post(reverse('seguimiento_paciente', args=[self.paciente.id]), data)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self.paciente.seguimientos.count(), 0)

    def test_timeline_unifica_consultas_y_seguimientos(self):
        Consulta.objects.create(
            paciente=self.paciente, peso_kg=20, talla_cm=110,
            imc_calculado=16.53, clasificacion='Normal')
        Seguimiento.objects.create(
            paciente=self.paciente, fecha=date.today(), peso_kg=19, talla_cm=108)
        resp = self.client.get(reverse('seguimiento_paciente', args=[self.paciente.id]))
        self.assertEqual(resp.context['total_mediciones'], 2)
        self.assertEqual(len(resp.context['imcs']), 2)
