from datetime import date

from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

from apps.pacientes.models import Paciente
from apps.recomendaciones.models import Recomendacion
from .models import ReglaExperto, Consulta
from .inferencia import evaluar_reglas, calcular_imc
from .oms import zscore_imc, clasificar_por_zscore, valorar_oms


class CalcularIMCTests(TestCase):
    def test_imc_correcto(self):
        self.assertEqual(calcular_imc(20, 110), 16.53)

    def test_talla_cero_no_rompe(self):
        self.assertIsNone(calcular_imc(20, 0))


class MotorReglasTests(TestCase):
    def setUp(self):
        # Réplica simplificada de las reglas semilla (fixtures/reglas.json)
        ReglaExperto.objects.create(
            codigo='R-001', descripcion='Severa', imc_min=0, imc_max=16,
            edad_min=5, edad_max=99, nivel_se='cualquiera', nivel_actividad='cualquiera',
            clasificacion='Desnutrición severa', observacion='...', prioridad=10)
        ReglaExperto.objects.create(
            codigo='R-002', descripcion='Moderada', imc_min=16, imc_max=18.5,
            edad_min=5, edad_max=99, nivel_se='bajo', nivel_actividad='cualquiera',
            clasificacion='Desnutrición moderada', observacion='...', prioridad=8)
        ReglaExperto.objects.create(
            codigo='R-003', descripcion='Normal', imc_min=18.5, imc_max=25,
            edad_min=None, edad_max=None, nivel_se='cualquiera', nivel_actividad='cualquiera',
            clasificacion='Normal', observacion='...', prioridad=5)
        ReglaExperto.objects.create(
            codigo='R-004', descripcion='Sobrepeso', imc_min=25, imc_max=60,
            edad_min=5, edad_max=99, nivel_se='cualquiera', nivel_actividad='cualquiera',
            clasificacion='Sobrepeso / Obesidad', observacion='...', prioridad=7)

    def test_imc_bajo_activa_severa(self):
        regla = evaluar_reglas(imc=14, edad=8, nivel_se='bajo', nivel_actividad='baja')
        self.assertEqual(regla.codigo, 'R-001')

    def test_imc_moderado_nivel_bajo(self):
        regla = evaluar_reglas(imc=17, edad=8, nivel_se='bajo', nivel_actividad='baja')
        self.assertEqual(regla.codigo, 'R-002')

    def test_imc_normal(self):
        regla = evaluar_reglas(imc=20, edad=8, nivel_se='medio', nivel_actividad='alta')
        self.assertEqual(regla.codigo, 'R-003')

    def test_imc_alto_sobrepeso(self):
        regla = evaluar_reglas(imc=28, edad=8, nivel_se='alto', nivel_actividad='baja')
        self.assertEqual(regla.codigo, 'R-004')

    def test_limite_inferior_es_inclusivo(self):
        # imc == imc_min debe entrar en la regla (>=)
        regla = evaluar_reglas(imc=16, edad=8, nivel_se='bajo', nivel_actividad='baja')
        self.assertEqual(regla.codigo, 'R-002')

    def test_limite_superior_es_exclusivo(self):
        # imc == imc_max NO debe entrar en esa regla, cae en la siguiente
        regla = evaluar_reglas(imc=18.5, edad=8, nivel_se='bajo', nivel_actividad='baja')
        self.assertEqual(regla.codigo, 'R-003')

    def test_moderada_no_aplica_a_nivel_alto(self):
        # Con IMC moderado pero nivel_se alto, R-002 (nivel_se=bajo) no aplica -> None
        regla = evaluar_reglas(imc=17, edad=8, nivel_se='alto', nivel_actividad='baja')
        self.assertIsNone(regla)

    def test_edad_fuera_de_rango_no_activa(self):
        # Un bebé de 2 años no cumple edad_min=5 de R-001
        regla = evaluar_reglas(imc=14, edad=2, nivel_se='bajo', nivel_actividad='baja')
        self.assertIsNone(regla)

    def test_sin_reglas_retorna_none(self):
        ReglaExperto.objects.all().delete()
        self.assertIsNone(evaluar_reglas(imc=20, edad=8, nivel_se='bajo', nivel_actividad='baja'))


class ZScoreOMSTests(TestCase):
    """Valida la fórmula LMS contra valores ancla de la tabla oficial OMS 2007
    (niños, 61 meses): M=15.2641, SD1=16.645, SD2=18.259, SD2neg=13.031."""

    def test_mediana_da_zscore_cero(self):
        self.assertAlmostEqual(zscore_imc(15.2641, 61, 'M'), 0.0, delta=0.02)

    def test_sd1_da_zscore_uno(self):
        self.assertAlmostEqual(zscore_imc(16.645, 61, 'M'), 1.0, delta=0.02)

    def test_sd2_da_zscore_dos(self):
        self.assertAlmostEqual(zscore_imc(18.259, 61, 'M'), 2.0, delta=0.02)

    def test_sd2neg_da_zscore_menos_dos(self):
        self.assertAlmostEqual(zscore_imc(13.031, 61, 'M'), -2.0, delta=0.02)

    def test_fuera_de_rango_de_edad_retorna_none(self):
        self.assertIsNone(zscore_imc(15, 40, 'M'))   # < 5 años
        self.assertIsNone(zscore_imc(15, 300, 'M'))  # > 19 años

    def test_sexo_desconocido_retorna_none(self):
        self.assertIsNone(zscore_imc(15, 61, None))
        self.assertIsNone(zscore_imc(15, 61, 'X'))


class ClasificacionOMSTests(TestCase):
    def test_cortes_oms(self):
        self.assertEqual(clasificar_por_zscore(-3.5), 'Delgadez severa')
        self.assertEqual(clasificar_por_zscore(-2.5), 'Delgadez')
        self.assertEqual(clasificar_por_zscore(0.0), 'Normal')
        self.assertEqual(clasificar_por_zscore(1.5), 'Sobrepeso')
        self.assertEqual(clasificar_por_zscore(3.0), 'Obesidad')
        self.assertIsNone(clasificar_por_zscore(None))

    def test_diferencia_con_umbral_adulto(self):
        # Un niño de 5 años (61 meses) con IMC 12.5 sería "desnutrición severa"
        # con umbrales de adulto (<16), pero según OMS es "Delgadez" (no severa):
        # 12.5 cae entre SD3neg (12.118) y SD2neg (13.031), es decir -3 < z < -2.
        z, clasificacion = valorar_oms(12.5, 61, 'M')
        self.assertTrue(-3 < z < -2, f'z={z} fuera del rango esperado')
        self.assertEqual(clasificacion, 'Delgadez')


class RecomendacionPDFTests(TestCase):
    def setUp(self):
        User.objects.create_user('nutri', password='clave-segura-123')
        self.client.login(username='nutri', password='clave-segura-123')
        paciente = Paciente.objects.create(
            nombre_completo='María Niña', sexo='F',
            fecha_nacimiento=date(2016, 1, 1), peso_kg=18, talla_cm=105)
        consulta = Consulta.objects.create(
            paciente=paciente, peso_kg=18, talla_cm=105,
            imc_calculado=16.33, clasificacion='Normal',
            clasificacion_oms='Normal', zscore_imc=0.1)
        self.reco = Recomendacion.objects.create(
            consulta=consulta, grupos_alimentarios='Cereales',
            detalle='Dieta equilibrada', detalle_ia='Desayuno: avena.\nAlmuerzo: arroz.')

    def test_pdf_requiere_login(self):
        self.client.logout()
        resp = self.client.get(reverse('recomendacion_pdf', args=[self.reco.id]))
        self.assertEqual(resp.status_code, 302)

    def test_pdf_se_genera(self):
        resp = self.client.get(reverse('recomendacion_pdf', args=[self.reco.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp['Content-Type'], 'application/pdf')
        # Un PDF válido empieza con la firma %PDF
        self.assertTrue(resp.content.startswith(b'%PDF'))
