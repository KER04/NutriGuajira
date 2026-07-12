from datetime import date

from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

from .models import Paciente
from .utils import calcular_imc
from .forms import PacienteForm, RepresentanteForm


class CalcularIMCTests(TestCase):
    def test_imc_correcto(self):
        # 20 kg, 110 cm -> 20 / 1.1^2 = 16.53
        self.assertEqual(calcular_imc(20, 110), 16.53)

    def test_talla_cero_retorna_none(self):
        self.assertIsNone(calcular_imc(20, 0))

    def test_valores_invalidos_retornan_none(self):
        self.assertIsNone(calcular_imc(None, None))
        self.assertIsNone(calcular_imc('abc', 'xyz'))


class PacienteModelTests(TestCase):
    def _paciente(self, **kwargs):
        defaults = dict(
            nombre_completo='Niño Prueba',
            fecha_nacimiento=date(2015, 1, 1),
            peso_kg=20,
            talla_cm=110,
        )
        defaults.update(kwargs)
        return Paciente.objects.create(**defaults)

    def test_edad_se_calcula_bien(self):
        paciente = self._paciente(fecha_nacimiento=date(2015, 1, 1))
        esperada = date.today().year - 2015
        if (date.today().month, date.today().day) < (1, 1):
            esperada -= 1
        self.assertEqual(paciente.edad, esperada)

    def test_property_imc(self):
        paciente = self._paciente(peso_kg=20, talla_cm=110)
        self.assertEqual(paciente.imc, 16.53)


class RepresentanteFormTests(TestCase):
    def _datos(self, **kwargs):
        datos = dict(nombre_completo='Ana Pérez', telefono='3001234567', parentesco='madre')
        datos.update(kwargs)
        return datos

    def test_form_valido(self):
        self.assertTrue(RepresentanteForm(data=self._datos()).is_valid())

    def test_telefono_con_letras_invalido(self):
        form = RepresentanteForm(data=self._datos(telefono='no-es-numero'))
        self.assertFalse(form.is_valid())
        self.assertIn('telefono', form.errors)

    def test_telefono_muy_corto_invalido(self):
        form = RepresentanteForm(data=self._datos(telefono='123'))
        self.assertFalse(form.is_valid())


class PacienteFormTests(TestCase):
    def _datos(self, **kwargs):
        datos = dict(
            nombre_completo='Niño Prueba',
            sexo='M',
            fecha_nacimiento='2015-01-01',
            institucion='Colegio X',
            peso_kg='20',
            talla_cm='110',
            nivel_socioeconomico='bajo',
            nivel_actividad='baja',
            alergias='maní, leche',
        )
        datos.update(kwargs)
        return datos

    def test_form_valido(self):
        self.assertTrue(PacienteForm(data=self._datos()).is_valid())

    def test_fecha_futura_invalida(self):
        futura = date(date.today().year + 1, 1, 1).isoformat()
        form = PacienteForm(data=self._datos(fecha_nacimiento=futura))
        self.assertFalse(form.is_valid())
        self.assertIn('fecha_nacimiento', form.errors)

    def test_peso_negativo_invalido(self):
        form = PacienteForm(data=self._datos(peso_kg='-5'))
        self.assertFalse(form.is_valid())
        self.assertIn('peso_kg', form.errors)

    def test_alergias_list_parsea_comas(self):
        form = PacienteForm(data=self._datos(alergias=' maní , leche ,, '))
        self.assertTrue(form.is_valid())
        self.assertEqual(form.alergias_list(), ['maní', 'leche'])


class RegistrarPacienteViewTests(TestCase):
    def setUp(self):
        User.objects.create_user('nutri', password='clave-segura-123')
        self.client.login(username='nutri', password='clave-segura-123')

    def test_requiere_login(self):
        self.client.logout()
        resp = self.client.get(reverse('registrar_paciente'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login/', resp['Location'])

    def test_post_valido_crea_paciente_y_alergias(self):
        data = {
            'paciente-nombre_completo': 'María Niña',
            'paciente-sexo': 'F',
            'paciente-fecha_nacimiento': '2016-05-10',
            'paciente-institucion': 'Fundación Sol',
            'paciente-peso_kg': '18',
            'paciente-talla_cm': '105',
            'paciente-nivel_socioeconomico': 'bajo',
            'paciente-nivel_actividad': 'moderada',
            'paciente-alergias': 'maní, huevo',
            'rep-nombre_completo': 'Ana Pérez',
            'rep-telefono': '3009998888',
            'rep-parentesco': 'madre',
        }
        resp = self.client.post(reverse('registrar_paciente'), data)
        self.assertEqual(resp.status_code, 302)
        paciente = Paciente.objects.get(nombre_completo='María Niña')
        self.assertEqual(paciente.sexo, 'F')
        self.assertEqual(paciente.alergias.count(), 2)
        self.assertIsNotNone(paciente.representante)

    def test_post_invalido_no_crea_paciente(self):
        resp = self.client.post(reverse('registrar_paciente'), {'nombre_completo': ''})
        self.assertEqual(resp.status_code, 200)  # re-renderiza con errores
        self.assertEqual(Paciente.objects.count(), 0)
