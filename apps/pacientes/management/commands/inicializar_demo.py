import os

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (
        "Inicializa el despliegue: crea el superusuario desde variables de "
        "entorno y carga los datos iniciales (catálogo PAE y reglas) si faltan. "
        "Es idempotente: se puede ejecutar en cada arranque sin duplicar datos."
    )

    def handle(self, *args, **options):
        self._crear_superusuario()
        self._cargar_datos_iniciales()

    def _crear_superusuario(self):
        User = get_user_model()
        username = os.getenv('DJANGO_SUPERUSER_USERNAME')
        password = os.getenv('DJANGO_SUPERUSER_PASSWORD')
        email = os.getenv('DJANGO_SUPERUSER_EMAIL', '')

        if not username or not password:
            self.stdout.write('Sin DJANGO_SUPERUSER_USERNAME/PASSWORD; se omite el superusuario.')
            return
        if User.objects.filter(username=username).exists():
            self.stdout.write(f'El superusuario "{username}" ya existe.')
            return

        User.objects.create_superuser(username=username, email=email, password=password)
        self.stdout.write(self.style.SUCCESS(f'Superusuario "{username}" creado.'))

    def _cargar_datos_iniciales(self):
        from apps.recomendaciones.models import Alimento
        from apps.valoracion.models import ReglaExperto

        if ReglaExperto.objects.exists() or Alimento.objects.exists():
            self.stdout.write('Los datos iniciales ya existen; no se recargan.')
            return

        call_command('loaddata', 'datos_iniciales')
        call_command('loaddata', 'reglas')
        self.stdout.write(self.style.SUCCESS('Datos iniciales cargados.'))
