"""
Run the backend on a laptop without Docker or Redis.

    export DJANGO_SETTINGS_MODULE=config.settings.local

Needs a PostgreSQL database (default name: nepaldental_dev) that the current
OS user can reach. Cache, sessions, channels and Celery all run in-process.
"""
import getpass

from .base import *  # noqa: F401,F403
from .base import DATABASES, REST_FRAMEWORK, config

DEBUG = True
ALLOWED_HOSTS = ['localhost', '127.0.0.1', '[::1]', 'testserver']

DATABASES['default'].update({
    'NAME': config('LOCAL_DB_NAME', default='nepaldental_dev'),
    'USER': config('LOCAL_DB_USER', default=getpass.getuser()),
    'PASSWORD': config('LOCAL_DB_PASSWORD', default=''),
    'HOST': config('LOCAL_DB_HOST', default='localhost'),
})

CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}
SESSION_ENGINE = 'django.contrib.sessions.backends.db'
CHANNEL_LAYERS = {'default': {'BACKEND': 'channels.layers.InMemoryChannelLayer'}}

CELERY_TASK_ALWAYS_EAGER = True
CELERY_BROKER_URL = 'memory://'
CELERY_RESULT_BACKEND = 'cache+memory://'

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
STORAGES['staticfiles'] = {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}
STATICFILES_DIRS = []

CORS_ALLOWED_ORIGINS = ['http://localhost:3000', 'http://127.0.0.1:3000']

REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {
    'anon': '10000/hour',
    'public_read': '100000/hour',
    'submission': '1000/hour',
    'user': '10000/hour',
    'auth': '1000/hour',
    'ai_assistant': '300/hour',
}

# Console only: the file handler in base.py needs a backend/logs directory.
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': 'WARNING'},
}

# No model uses geometry fields, so GeoDjango (and the GDAL library) can be skipped.
INSTALLED_APPS = [app for app in INSTALLED_APPS if app != 'django.contrib.gis']  # noqa: F405
DATABASES['default']['ENGINE'] = 'django.db.backends.postgresql'
