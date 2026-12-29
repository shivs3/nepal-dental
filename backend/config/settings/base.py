import os
from pathlib import Path
from datetime import timedelta
from decouple import config, Csv
from django.urls import reverse_lazy
from django.utils.translation import gettext_lazy as _
from utils.admin_helpers import may_edit_seo_or_view, may_view

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config('DJANGO_SECRET_KEY', default='change-me-in-production-use-strong-secret-key')

DEBUG = config('DEBUG', default=False, cast=bool)

ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=Csv())

DJANGO_APPS = [
    'unfold',
    'unfold.contrib.filters',
    'unfold.contrib.forms',
    'unfold.contrib.inlines',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',
    'django.contrib.gis',
]

THIRD_PARTY_APPS = [
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'django_filters',
    'channels',
    'drf_spectacular',
    'storages',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    'django_celery_beat',
    'django_celery_results',
]

LOCAL_APPS = [
    'apps.accounts',
    'apps.users',
    'apps.clinics',
    'apps.dentists',
    'apps.appointments',
    'apps.payments',
    'apps.reviews',
    'apps.ai_assistant',
    'apps.notifications',
    'apps.search',
    'apps.emergency',
    'apps.blog',
    'apps.dashboard',
    'apps.chat',
    'apps.uploads',
    'apps.admin_panel',
    'apps.directory',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',
    'utils.middleware.RequestLoggingMiddleware',
    'utils.middleware.SecurityHeadersMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME', default='nepaldental'),
        'USER': config('DB_USER', default='postgres'),
        'PASSWORD': config('DB_PASSWORD', default='postgres'),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
        'OPTIONS': {
            'connect_timeout': 10,
        },
        'CONN_MAX_AGE': 60,
    }
}

REDIS_URL = config('REDIS_URL', default='redis://localhost:6379/0')

CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': REDIS_URL,
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            'MAX_ENTRIES': 1000,
        }
    }
}

SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
SESSION_CACHE_ALIAS = 'default'

CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            'hosts': [REDIS_URL],
        },
    },
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kathmandu'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

AUTH_USER_MODEL = 'accounts.User'
LOGIN_REDIRECT_URL = '/admin/'  # The only sign-in page Django serves is the admin's.

UNFOLD = {
    "SITE_TITLE": "NepalDental Admin",
    "SITE_HEADER": "NepalDental",
    "SITE_URL": "/",
    "SITE_ICON": None,
    "SITE_SYMBOL": "medical_services",
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": False,
    "ENVIRONMENT": "utils.admin_helpers.environment_callback",
    "DASHBOARD_CALLBACK": "utils.admin_helpers.dashboard_callback",
    "COLORS": {
        "primary": {
            "50":  "240 249 255",
            "100": "224 242 254",
            "200": "186 230 253",
            "300": "125 211 252",
            "400": "56 189 248",
            "500": "14 165 233",
            "600": "2 132 199",
            "700": "3 105 161",
            "800": "7 89 133",
            "900": "12 74 110",
            "950": "8 47 73",
        },
    },
    "SIDEBAR": {
        "show_search": True,
        "show_all_applications": False,
        "navigation": [
            {
                "title": _("Overview"),
                "separator": False,
                "items": [
                    {
                        "title": _("Dashboard"),
                        "icon": "dashboard",
                        "link": reverse_lazy("admin:index"),
                    },
                ],
            },
            {
                "title": _("Waiting for review"),
                "separator": True,
                "items": [
                    {
                        "title": _("Clinic submissions"),
                        "icon": "inbox",
                        "link": reverse_lazy("admin:directory_clinicsubmission_changelist"),
                        "permission": may_view("directory.clinicsubmission"),
                    },
                    {
                        "title": _("Appointment requests"),
                        "icon": "event_note",
                        "link": reverse_lazy("admin:directory_appointmentrequest_changelist"),
                        "permission": may_view("directory.appointmentrequest"),
                    },
                    {
                        "title": _("Possible duplicates"),
                        "icon": "content_copy",
                        "link": reverse_lazy("admin:directory_duplicatecandidate_changelist"),
                        "permission": may_view("directory.duplicatecandidate"),
                    },
                ],
            },
            {
                "title": _("Directory"),
                "separator": True,
                "items": [
                    {
                        "title": _("Treatments"),
                        "icon": "dentistry",
                        "link": reverse_lazy("admin:directory_treatment_changelist"),
                        "permission": may_edit_seo_or_view("directory.treatment"),
                    },
                    {
                        "title": _("Prices"),
                        "icon": "sell",
                        "link": reverse_lazy("admin:directory_treatmentprice_changelist"),
                        "permission": may_view("directory.treatmentprice"),
                    },
                    {
                        "title": _("Locations"),
                        "icon": "location_on",
                        "link": reverse_lazy("admin:directory_location_changelist"),
                        "permission": may_edit_seo_or_view("directory.location"),
                    },
                    {
                        "title": _("Sources"),
                        "icon": "source",
                        "link": reverse_lazy("admin:directory_datasource_changelist"),
                        "permission": may_view("directory.datasource"),
                    },
                    {
                        "title": _("Verification history"),
                        "icon": "fact_check",
                        "link": reverse_lazy("admin:directory_verificationhistory_changelist"),
                        "permission": may_view("directory.verificationhistory"),
                    },
                ],
            },
            {
                "title": _("Website"),
                "separator": True,
                "items": [
                    {
                        "title": _("Pages"),
                        "icon": "web",
                        "link": reverse_lazy("admin:directory_staticpage_changelist"),
                        "permission": may_edit_seo_or_view("directory.staticpage"),
                    },
                    {
                        "title": _("Homepage"),
                        "icon": "home",
                        "link": reverse_lazy("admin:directory_homepagesection_changelist"),
                        "permission": may_view("directory.homepagesection"),
                    },
                    {
                        "title": _("Questions and answers"),
                        "icon": "help",
                        "link": reverse_lazy("admin:directory_faq_changelist"),
                        "permission": may_view("directory.faq"),
                    },
                    {
                        "title": _("Banners"),
                        "icon": "campaign",
                        "link": reverse_lazy("admin:directory_banner_changelist"),
                        "permission": may_view("directory.banner"),
                    },
                    {
                        "title": _("Testimonials"),
                        "icon": "format_quote",
                        "link": reverse_lazy("admin:directory_testimonial_changelist"),
                        "permission": may_view("directory.testimonial"),
                    },
                    {
                        "title": _("Redirects"),
                        "icon": "shortcut",
                        "link": reverse_lazy("admin:directory_redirect_changelist"),
                        "permission": may_view("directory.redirect"),
                    },
                    {
                        "title": _("Site configuration"),
                        "icon": "tune",
                        "link": reverse_lazy("admin:directory_siteconfiguration_changelist"),
                        "permission": may_view("directory.siteconfiguration"),
                    },
                ],
            },
            {
                "title": _("People"),
                "separator": True,
                "items": [
                    {
                        "title": _("Users"),
                        "icon": "person",
                        "link": reverse_lazy("admin:accounts_user_changelist"),
                        "permission": may_view("accounts.user"),
                    },
                    {
                        "title": _("User Profiles"),
                        "icon": "account_circle",
                        "link": reverse_lazy("admin:users_userprofile_changelist"),
                        "permission": may_view("users.userprofile"),
                    },
                    {
                        "title": _("Medical Histories"),
                        "icon": "history",
                        "link": reverse_lazy("admin:users_medicalhistory_changelist"),
                        "permission": may_view("users.medicalhistory"),
                    },
                    {
                        "title": _("Patient Documents"),
                        "icon": "folder_open",
                        "link": reverse_lazy("admin:users_patientdocument_changelist"),
                        "permission": may_view("users.patientdocument"),
                    },
                ],
            },
            {
                "title": _("Clinics & Dentists"),
                "separator": True,
                "items": [
                    {
                        "title": _("Clinics"),
                        "icon": "local_hospital",
                        "link": reverse_lazy("admin:clinics_clinic_changelist"),
                        "permission": may_edit_seo_or_view("clinics.clinic"),
                    },
                    {
                        "title": _("Clinic Services"),
                        "icon": "medical_services",
                        "link": reverse_lazy("admin:clinics_clinicservice_changelist"),
                        "permission": may_view("clinics.clinicservice"),
                    },
                    {
                        "title": _("Verification Docs"),
                        "icon": "verified",
                        "link": reverse_lazy("admin:clinics_clinicverificationdocument_changelist"),
                        "permission": may_view("clinics.clinicverificationdocument"),
                    },
                    {
                        "title": _("Dentists"),
                        "icon": "badge",
                        "link": reverse_lazy("admin:dentists_dentist_changelist"),
                        "permission": may_view("dentists.dentist"),
                    },
                    {
                        "title": _("Dentist Availability"),
                        "icon": "event_available",
                        "link": reverse_lazy("admin:dentists_dentistavailability_changelist"),
                        "permission": may_view("dentists.dentistavailability"),
                    },
                    {
                        "title": _("Dentist Leaves"),
                        "icon": "event_busy",
                        "link": reverse_lazy("admin:dentists_dentistleave_changelist"),
                        "permission": may_view("dentists.dentistleave"),
                    },
                ],
            },
            {
                "title": _("Appointments"),
                "separator": True,
                "items": [
                    {
                        "title": _("Appointments"),
                        "icon": "calendar_month",
                        "link": reverse_lazy("admin:appointments_appointment_changelist"),
                        "permission": may_view("appointments.appointment"),
                    },
                    {
                        "title": _("Slots"),
                        "icon": "schedule",
                        "link": reverse_lazy("admin:appointments_appointmentslot_changelist"),
                        "permission": may_view("appointments.appointmentslot"),
                    },
                    {
                        "title": _("Waitlist"),
                        "icon": "queue",
                        "link": reverse_lazy("admin:appointments_waitlistentry_changelist"),
                        "permission": may_view("appointments.waitlistentry"),
                    },
                ],
            },
            {
                "title": _("Payments"),
                "separator": True,
                "items": [
                    {
                        "title": _("Payments"),
                        "icon": "payments",
                        "link": reverse_lazy("admin:payments_payment_changelist"),
                        "permission": may_view("payments.payment"),
                    },
                    {
                        "title": _("Refunds"),
                        "icon": "currency_exchange",
                        "link": reverse_lazy("admin:payments_paymentrefund_changelist"),
                        "permission": may_view("payments.paymentrefund"),
                    },
                    {
                        "title": _("Invoices"),
                        "icon": "receipt_long",
                        "link": reverse_lazy("admin:payments_invoice_changelist"),
                        "permission": may_view("payments.invoice"),
                    },
                ],
            },
            {
                "title": _("Reviews & Blog"),
                "separator": True,
                "items": [
                    {
                        "title": _("Reviews"),
                        "icon": "star",
                        "link": reverse_lazy("admin:reviews_review_changelist"),
                        "permission": may_view("reviews.review"),
                    },
                    {
                        "title": _("Blog Posts"),
                        "icon": "article",
                        "link": reverse_lazy("admin:blog_blogpost_changelist"),
                        "permission": may_edit_seo_or_view("blog.blogpost"),
                    },
                    {
                        "title": _("Blog Categories"),
                        "icon": "category",
                        "link": reverse_lazy("admin:blog_blogcategory_changelist"),
                        "permission": may_view("blog.blogcategory"),
                    },
                    {
                        "title": _("Blog Comments"),
                        "icon": "comment",
                        "link": reverse_lazy("admin:blog_blogcomment_changelist"),
                        "permission": may_view("blog.blogcomment"),
                    },
                ],
            },
            {
                "title": _("Communication"),
                "separator": True,
                "items": [
                    {
                        "title": _("Notifications"),
                        "icon": "notifications",
                        "link": reverse_lazy("admin:notifications_notification_changelist"),
                        "permission": may_view("notifications.notification"),
                    },
                    {
                        "title": _("Chat Rooms"),
                        "icon": "chat",
                        "link": reverse_lazy("admin:chat_chatroom_changelist"),
                        "permission": may_view("chat.chatroom"),
                    },
                    {
                        "title": _("Push Tokens"),
                        "icon": "devices",
                        "link": reverse_lazy("admin:notifications_pushtoken_changelist"),
                        "permission": may_view("notifications.pushtoken"),
                    },
                ],
            },
            {
                "title": _("Emergency"),
                "separator": True,
                "items": [
                    {
                        "title": _("Emergency Requests"),
                        "icon": "emergency",
                        "link": reverse_lazy("admin:emergency_emergencyrequest_changelist"),
                        "permission": may_view("emergency.emergencyrequest"),
                    },
                    {
                        "title": _("Emergency Clinics"),
                        "icon": "local_emergency",
                        "link": reverse_lazy("admin:emergency_emergencyclinic_changelist"),
                        "permission": may_view("emergency.emergencyclinic"),
                    },
                ],
            },
            {
                "title": _("AI Assistant"),
                "separator": True,
                "items": [
                    {
                        "title": _("Conversations"),
                        "icon": "smart_toy",
                        "link": reverse_lazy("admin:ai_assistant_aiconversation_changelist"),
                        "permission": may_view("ai_assistant.aiconversation"),
                    },
                    {
                        "title": _("Knowledge Base"),
                        "icon": "psychology",
                        "link": reverse_lazy("admin:ai_assistant_dentalknowledgebase_changelist"),
                        "permission": may_view("ai_assistant.dentalknowledgebase"),
                    },
                    {
                        "title": _("Symptom Assessments"),
                        "icon": "symptoms",
                        "link": reverse_lazy("admin:ai_assistant_symptomassessment_changelist"),
                        "permission": may_view("ai_assistant.symptomassessment"),
                    },
                ],
            },
            {
                "title": _("System"),
                "separator": True,
                "items": [
                    {
                        "title": _("System Settings"),
                        "icon": "settings",
                        "link": reverse_lazy("admin:admin_panel_systemsetting_changelist"),
                        "permission": may_view("admin_panel.systemsetting"),
                    },
                    {
                        "title": _("Audit Logs"),
                        "icon": "manage_search",
                        "link": reverse_lazy("admin:accounts_auditlog_changelist"),
                        "permission": may_view("accounts.auditlog"),
                    },
                    {
                        "title": _("Periodic Tasks"),
                        "icon": "event_repeat",
                        "link": reverse_lazy("admin:django_celery_beat_periodictask_changelist"),
                        "permission": may_view("django_celery_beat.periodictask"),
                    },
                ],
            },
        ],
    },
}

SITE_ID = 1

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_PAGINATION_CLASS': 'utils.pagination.StandardResultsPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_THROTTLE_CLASSES': [
        'utils.throttling.VisitorRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'public_read': '3000/hour',
        'submission': '10/hour',
        'user': '1000/hour',
        'auth': '20/hour',
        'ai_assistant': '30/hour',
    },
    # Proxies in front of Django (nginx). Without this the client could choose its own IP.
    'NUM_PROXIES': config('NUM_PROXIES', default=1, cast=int),
    'EXCEPTION_HANDLER': 'utils.exceptions.custom_exception_handler',
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
    'ALGORITHM': 'HS256',
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_TOKEN_CLASSES': ('rest_framework_simplejwt.tokens.AccessToken',),
}

SPECTACULAR_SETTINGS = {
    'TITLE': 'NepalDental API',
    'DESCRIPTION': 'AI-powered Dental Appointment Booking Platform for Nepal',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'COMPONENT_SPLIT_REQUEST': True,
    'SWAGGER_UI_SETTINGS': {
        'persistAuthorization': True,
    },
}

CORS_ALLOWED_ORIGINS = config('CORS_ALLOWED_ORIGINS', default='http://localhost:3000', cast=Csv())
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    'accept', 'accept-encoding', 'authorization', 'content-type',
    'dnt', 'origin', 'user-agent', 'x-csrftoken', 'x-requested-with',
]

# Celery
CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
# One of the queues the worker listens to (docker-compose.yml, scripts/supervisor).
CELERY_TASK_DEFAULT_QUEUE = 'default'
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'

# Email
EMAIL_BACKEND = config('EMAIL_BACKEND', default='django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = True
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='NepalDental <noreply@nepaldental.com>')

# OpenAI
OPENAI_API_KEY = config('OPENAI_API_KEY', default='')
OPENAI_MODEL = config('OPENAI_MODEL', default='gpt-4o-mini')

# Khalti Payment
KHALTI_SECRET_KEY = config('KHALTI_SECRET_KEY', default='')
KHALTI_PUBLIC_KEY = config('KHALTI_PUBLIC_KEY', default='')

# eSewa Payment
ESEWA_MERCHANT_CODE = config('ESEWA_MERCHANT_CODE', default='')
ESEWA_SECRET_KEY = config('ESEWA_SECRET_KEY', default='')

# Stripe
STRIPE_SECRET_KEY = config('STRIPE_SECRET_KEY', default='')
STRIPE_PUBLISHABLE_KEY = config('STRIPE_PUBLISHABLE_KEY', default='')
STRIPE_WEBHOOK_SECRET = config('STRIPE_WEBHOOK_SECRET', default='')

# Google OAuth
GOOGLE_CLIENT_ID = config('GOOGLE_CLIENT_ID', default='')
GOOGLE_CLIENT_SECRET = config('GOOGLE_CLIENT_SECRET', default='')

# SMS (for OTP)
SMS_API_KEY = config('SMS_API_KEY', default='')

# Google Maps
GOOGLE_MAPS_API_KEY = config('GOOGLE_MAPS_API_KEY', default='')

# Storage
USE_S3 = config('USE_S3', default=False, cast=bool)
if USE_S3:
    AWS_ACCESS_KEY_ID = config('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = config('AWS_SECRET_ACCESS_KEY')
    AWS_STORAGE_BUCKET_NAME = config('AWS_STORAGE_BUCKET_NAME')
    AWS_S3_REGION_NAME = config('AWS_S3_REGION_NAME', default='ap-south-1')
    AWS_S3_CUSTOM_DOMAIN = f'{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com'
    STORAGES['default'] = {'BACKEND': 'storages.backends.s3boto3.S3Boto3Storage'}

# Sentry
SENTRY_DSN = config('SENTRY_DSN', default='')

# OTP settings
OTP_EXPIRY_MINUTES = 10
OTP_MAX_ATTEMPTS = 5

# Shared with the Next.js server so its page rendering is not rate limited as one visitor.
INTERNAL_API_KEY = config('INTERNAL_API_KEY', default='')

# Frontend URL
FRONTEND_URL = config('FRONTEND_URL', default='http://localhost:3000')

# Allauth
ACCOUNT_LOGIN_METHODS = {'email'}
ACCOUNT_SIGNUP_FIELDS = ['email*', 'password1*', 'password2*']
ACCOUNT_EMAIL_VERIFICATION = 'optional'
SOCIALACCOUNT_AUTO_SIGNUP = True

# The file handler fails at start-up if this folder is missing (it is not in git).
(BASE_DIR / 'logs').mkdir(exist_ok=True)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / 'logs/django.log',
            'maxBytes': 1024 * 1024 * 10,
            'backupCount': 5,
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'apps': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}
