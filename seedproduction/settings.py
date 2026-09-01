from pathlib import Path
import os
from datetime import time
from django.contrib.messages import constants as messages

BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY
SECRET_KEY = 'django-insecure-CHANGE-THIS'
DEBUG = True

ALLOWED_HOSTS = [
    '127.0.0.1',
    'localhost',
]
# ALLOWED_HOSTS = [
#     'sb.smeolbd.com',
#     'www.sb.smeolbd.com',
#     'smeolbd.com',
#     'www.smeolbd.com'
# ]


# Login URL
LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/permissions/dashboard/'

# APPS
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # third party
    'django_extensions',
    'widget_tweaks',
    'django.contrib.humanize',

    # your apps
    # 'myapp',
    'account',
    'bills',
    'seedbed',
    'land',
    'invoice',
    'investment',
    'dashboard',
    'common',
    'bank',
    'seedbuyer',
    'product',
    'seeddealer',
    'shareholder',
    'worker',
    'seed_growers',
    'permissions',
    'pagination',
]
# settings.py

MIDDLEWARE = [
    # ============================================================================
    # 1. SECURITY & CORE MIDDLEWARE (সবার আগে)
    # ============================================================================
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',  # Session - খুব গুরুত্বপূর্ণ
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    
    # ============================================================================
    # 2. AUTHENTICATION MIDDLEWARE
    # ============================================================================
    'django.contrib.auth.middleware.AuthenticationMiddleware',  # Auth - সেশন এর পরে
    'django.contrib.messages.middleware.MessageMiddleware',
    
    # ============================================================================
    # 3. CUSTOM MIDDLEWARE (Authentication এর পরে)
    # ============================================================================
    'account.middleware.AutoLogoutMiddleware',  # ✅ Auto logout - Auth এর পরে
    'permissions.middleware.PermissionMiddleware',  # Permission - Auth এবং AutoLogout এর পরে
    
    # ============================================================================
    # 4. FINAL MIDDLEWARE
    # ============================================================================
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


ROOT_URLCONF = 'seedproduction.urls'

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
                'account.context_processors.company_byear',
            ],
        },
    },
]

WSGI_APPLICATION = 'seedproduction.wsgi.application'


# settings.py তে ক্যাশ কনফিগার করুন

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'unique-snowflake',
    }
}


# DATABASE (SQLite for now)
# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.sqlite3',
#         'NAME': BASE_DIR / 'db.sqlite3',
#     }
# }

# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases
import os
from dotenv import load_dotenv

load_dotenv()


DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME'),
        'USER': os.getenv('DB_USER'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'HOST': os.getenv('DB_HOST'),
        'PORT': os.getenv('DB_PORT'),
    }
}

# INTERNATIONALIZATION
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Dhaka'
USE_I18N = True
USE_TZ = True

# STATIC / MEDIA
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# MESSAGE TAGS
MESSAGE_TAGS = {
    messages.DEBUG: 'alert-secondary',
    messages.INFO: 'alert-info',
    messages.SUCCESS: 'alert-success',
    messages.WARNING: 'alert-warning',
    messages.ERROR: 'alert-danger',
}

# CUSTOM SETTINGS
ATTENDANCE_LOCK_TIME = time(9, 0)
DANGEROUS_TOOLS_PIN = "4545"

# EMAIL (MOVE TO .env IN FUTURE)
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your-email@gmail.com'
EMAIL_HOST_PASSWORD = 'your-password'
DEFAULT_FROM_EMAIL = 'noreply@yourdomain.com'

# LOGGING
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'logs/messages.log',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}

# ============================================================================
# SESSION CONFIGURATION
# ============================================================================

# ✅ 10 মিনিট (600 সেকেন্ড) পর সেশন এক্সপায়ার হবে
SESSION_COOKIE_AGE = 600  # 10 minutes in seconds

# ✅ ব্রাউজার বন্ধ করলে সেশন মুছে যাবে (False রাখলে সেশন থাকবে)
SESSION_EXPIRE_AT_BROWSER_CLOSE = False

# ✅ প্রতি রিকোয়েস্টে সেশন রিফ্রেশ হবে (ব্যবহারকারী active থাকলে সেশন রিফ্রেশ হবে)
SESSION_SAVE_EVERY_REQUEST = True

# ✅ সেশন ইঞ্জিন (ডিফল্ট)
SESSION_ENGINE = 'django.contrib.sessions.backends.db'

# ✅ Cookie security (প্রোডাকশনের জন্য)
SESSION_COOKIE_SECURE = False  # True if using HTTPS
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'

# Session timeout message
SESSION_TIMEOUT_MESSAGE = 'Your session has expired due to inactivity. Please log in again to continue.'


# project/settings.py - ফাইলের শেষে যোগ করুন

# Matplotlib configuration for Django
import matplotlib
matplotlib.use('Agg')  # ✅ Non-interactive backend

# Optional: মেমোরি অপটিমাইজেশনের জন্য
import matplotlib.pyplot as plt
plt.rcParams['figure.dpi'] = 100
plt.rcParams['savefig.dpi'] = 100
plt.rcParams['figure.figsize'] = (10, 6)