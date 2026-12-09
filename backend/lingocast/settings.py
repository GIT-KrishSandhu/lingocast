import os
from pathlib import Path
from datetime import timedelta
import dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment: check project root .env first, then backend/.env
dotenv.load_dotenv(os.path.join(BASE_DIR.parent, '.env'))
dotenv.load_dotenv(os.path.join(BASE_DIR, '.env'))

SECRET_KEY = os.getenv('SECRET_KEY', 'lingocast-dev-secret-key-change-in-production-12345')
DEBUG = os.getenv('DEBUG', 'True') == 'True'
ALLOWED_HOSTS = [host.strip() for host in os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1,0.0.0.0').split(',')]

# Custom User Model
AUTH_USER_MODEL = 'authentication.StaffUser'

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third-party
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'django_filters',
    'drf_spectacular',

    # LingoCast Local Apps
    'apps.core',
    'apps.authentication',
    'apps.organizations',
    'apps.audience',
    'apps.segments',
    'apps.campaigns',
    'apps.templates',
    'apps.ai',
    'apps.channels',
    'apps.distributions',
    'apps.engagement',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'lingocast.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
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

WSGI_APPLICATION = 'lingocast.wsgi.application'

# PostgreSQL Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME', 'lingocast_db'),
        'USER': os.getenv('DB_USER', 'lingocast_user'),
        'PASSWORD': os.getenv('DB_PASSWORD', 'lingocast_password'),
        'HOST': os.getenv('DB_HOST', 'localhost'),
        'PORT': os.getenv('DB_PORT', '5432'),
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# CORS
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv('CORS_ALLOWED_ORIGINS', 'http://localhost:3000,http://127.0.0.1:3000').split(',')
    if origin.strip()
]
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
    'x-organization-id',
]

# REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'apps.core.authentication.DualJWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ),
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'EXCEPTION_HANDLER': 'apps.core.exceptions.custom_exception_handler',
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# Simple JWT
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=int(os.getenv('ACCESS_TOKEN_LIFETIME_MINUTES', 1440))),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=int(os.getenv('REFRESH_TOKEN_LIFETIME_DAYS', 7))),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': False,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
}

# Spectacular API Docs
SPECTACULAR_SETTINGS = {
    'TITLE': 'LingoCast API',
    'DESCRIPTION': 'AI-Powered Multilingual Public Awareness and Mass Communication Platform API',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
}

# Celery Configuration
CELERY_BROKER_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
CELERY_RESULT_BACKEND = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 180
CELERY_TASK_SOFT_TIME_LIMIT = 150

# AI Microservice Inter-Service Configuration
AI_SERVICE_URL = os.getenv('AI_SERVICE_URL', 'http://localhost:8001')
INTERNAL_SERVICE_KEY = os.getenv(
    'INTERNAL_SERVICE_KEY',
    'lingocast-internal-service-secret-key-change-in-production'
)

# Multi-Channel Delivery Safety & Provider Configuration (Stage 3.5 Phase 1)
# Global kill switch: must be explicitly True to allow any non-simulated channel delivery.
REAL_DELIVERY_ENABLED = os.getenv('REAL_DELIVERY_ENABLED', 'False').strip().lower() == 'true'

DELIVERY_CHANNEL_MODES = {
    'EMAIL': os.getenv('EMAIL_DELIVERY_MODE', 'SIMULATED').strip().upper(),
    'SMS': os.getenv('SMS_DELIVERY_MODE', 'SIMULATED').strip().upper(),
    'WHATSAPP': os.getenv('WHATSAPP_DELIVERY_MODE', 'SIMULATED').strip().upper(),
    'PUSH': os.getenv('PUSH_DELIVERY_MODE', 'SIMULATED').strip().upper(),
    'WEB_BROADCAST': os.getenv('WEB_BROADCAST_DELIVERY_MODE', 'SIMULATED').strip().upper(),
}

REAL_DELIVERY_ALLOWLIST_EMAILS = [
    item.strip().lower()
    for item in os.getenv('REAL_DELIVERY_ALLOWLIST_EMAILS', '').split(',')
    if item.strip()
]
REAL_DELIVERY_ALLOWLIST_PHONES = [
    item.strip()
    for item in os.getenv('REAL_DELIVERY_ALLOWLIST_PHONES', '').split(',')
    if item.strip()
]
REAL_DELIVERY_ALLOWLIST_RECIPIENT_IDS = [
    item.strip().lower()
    for item in os.getenv('REAL_DELIVERY_ALLOWLIST_RECIPIENT_IDS', '').split(',')
    if item.strip()
]
REAL_DELIVERY_MAX_PER_JOB = os.getenv('REAL_DELIVERY_MAX_PER_JOB', '5')

# Native Web Push (VAPID) Configuration (Server keeps VAPID_PRIVATE_KEY strictly private)
VAPID_PUBLIC_KEY = os.getenv('VAPID_PUBLIC_KEY', '').strip()
VAPID_PRIVATE_KEY = os.getenv('VAPID_PRIVATE_KEY', '').strip()
VAPID_CLAIM_EMAIL = os.getenv('VAPID_CLAIM_EMAIL', '').strip()

# Gmail SMTP Configuration (Stage 3.5 Phase 1B — keep credentials strictly server-side)
SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.gmail.com').strip()
SMTP_PORT = os.getenv('SMTP_PORT', '587').strip()
SMTP_USER = os.getenv('SMTP_USER', '').strip()
SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '').strip()
EMAIL_FROM_ADDRESS = os.getenv('EMAIL_FROM_ADDRESS', '').strip()
EMAIL_FROM_NAME = os.getenv('EMAIL_FROM_NAME', 'LingoCast').strip()
EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'True').strip().lower() == 'true'
SMTP_TIMEOUT_SECONDS = os.getenv('SMTP_TIMEOUT_SECONDS', '15').strip()

# Meta WhatsApp Business Cloud API Configuration (Stage 3.5 Phase 2)
WHATSAPP_ACCESS_TOKEN = os.getenv('WHATSAPP_ACCESS_TOKEN', '').strip()
WHATSAPP_PHONE_NUMBER_ID = os.getenv('WHATSAPP_PHONE_NUMBER_ID', '').strip()
WHATSAPP_BUSINESS_ACCOUNT_ID = os.getenv('WHATSAPP_BUSINESS_ACCOUNT_ID', '').strip()
WHATSAPP_API_VERSION = os.getenv('WHATSAPP_API_VERSION', 'v25.0').strip()
WHATSAPP_APP_SECRET = os.getenv('WHATSAPP_APP_SECRET', '').strip()
WHATSAPP_WEBHOOK_VERIFY_TOKEN = os.getenv('WHATSAPP_WEBHOOK_VERIFY_TOKEN', '').strip()
WHATSAPP_TIMEOUT_SECONDS = os.getenv('WHATSAPP_TIMEOUT_SECONDS', '15').strip()
