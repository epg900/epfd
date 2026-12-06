"""
WSGI config for the epfa project.

Expose the WSGI callable as a module-level variable named ``application``.
Example (gunicorn):  gunicorn epfa.wsgi:application
"""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "epfa.settings")

application = get_wsgi_application()
