"""
Django settings for the epfa file-sharing project (WSGI only).

No database, sessions or CSRF middleware are used: login is plain HTTP Basic
auth, done in epfa/views.py exactly like in the FastAPI version.
Optional environment variables: DJANGO_SECRET_KEY, DJANGO_DEBUG=1, DJANGO_ALLOWED_HOSTS=a.com,b.com
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insecure-change-me-before-deploying')
DEBUG = os.environ.get('DJANGO_DEBUG', '0') == '1'
ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', '*').split(',')

INSTALLED_APPS = []
MIDDLEWARE = []
DATABASES = {}

ROOT_URLCONF = 'epfa.urls'
WSGI_APPLICATION = 'epfa.wsgi.application'

# Jinja2 (like Jinja2Templates in FastAPI), so templates/index.html works unchanged.
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.jinja2.Jinja2',
        'DIRS': [BASE_DIR / 'templates'],
        'OPTIONS': {'environment': 'epfa.template_env.environment'},
    },
]

STATIC_URL = '/static/'

# Django limits one request to 100 uploaded files by default; the FastAPI version had no limit.
DATA_UPLOAD_MAX_NUMBER_FILES = None
