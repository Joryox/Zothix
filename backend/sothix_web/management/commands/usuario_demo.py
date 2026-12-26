"""python manage.py usuario_demo — crea (o actualiza) la cuenta de demostración con DEMO_USER y DEMO_PASSWORD de .env.

Sirve para entrar a «Fotos de entrenamiento». Es una cuenta normal (no administradora); la del admin de Django se crea
con python manage.py createsuperuser."""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from sothix.core.config import get_settings


class Command(BaseCommand):
    help = "Crea o actualiza la cuenta de demostración (DEMO_USER y DEMO_PASSWORD de .env)."

    def handle(self, *args, **opciones):
        st = get_settings()
        if not st.demo_password:
            raise CommandError("Falta DEMO_PASSWORD en .env (make env la genera).")
        Usuario = get_user_model()
        u, creado = Usuario.objects.get_or_create(username=st.demo_user, defaults={"first_name": "Demostración"})
        u.set_password(st.demo_password)
        u.is_active = True
        u.save()
        self.stdout.write(self.style.SUCCESS(f"Cuenta «{u.username}» {'creada' if creado else 'actualizada'}."))
