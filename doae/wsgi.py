"""Ponto de entrada WSGI (gunicorn, uWSGI etc.)."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "doae.settings")

application = get_wsgi_application()
