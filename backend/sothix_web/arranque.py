"""Configura Django cuando el código web se usa fuera del servidor (pruebas, docgen, línea de comandos)."""
import os

import django
from django.apps import apps

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sothix_web.settings")
if not apps.ready and not apps.loading:
    django.setup()
