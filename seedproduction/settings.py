"""
seedproduction/settings.py
────────────────────────────────────────────────────────────────────────
নিয়ম: সব import উপরে, তারপর BASE_DIR → .env load → সব config।
Secret/credential সব `.env` ফাইলে রাখুন, এই ফাইলে hardcode করবেন না।
"""

from pathlib import Path
import os
import warnings
from datetime import time

import matplotlib
matplotlib.use("Agg")                       # non-interactive backend
import matplotlib.pyplot as plt

from dotenv import load_dotenv
from django.contrib.messages import constants as messages


# ═══════════════════════════════════════════════════════════════════════
# 1. PATHS & ENVIRONMENT
# ═══════════════════════════════════════════════════════════════════════
BASE_DIR = Path(__file__).resolve().parent.parent

# `.env` ফাইল BASE_DIR-এ রাখুন। load_dotenv() ডিফল্টে cwd খোঁজে —
# explicit path দিলে manage.py যেখান থেকেই চালান না কেন ঠিক থাকবে।
load_dotenv(BASE_DIR / ".env")


# ═══════════════════════════════════════════════════════════════════════
# 2. SECURITY
# ═══════════════════════════════════════════════════════════════════════
DEBUG = os.getenv("DJANGO_DEBUG", "True").lower() == "true"

# Production-এ .env-এ SECRET_KEY বাধ্যতামূলক; DEBUG-এ fallback চলবে
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = SECRET_KEY or "django-insecure-CHANGE-THIS"
        warnings.warn(
            "DJANGO_SECRET_KEY সেট নেই — DEBUG=True-এর জন্য insecure fallback ব্যবহার হচ্ছে। "
            "Production-এ .env-এ DJANGO_SECRET_KEY সেট করুন।",
            RuntimeWarning, stacklevel=2,
        )
    else:
        from django.core.exceptions import ImproperlyConfigured
        raise ImproperlyConfigured("DJANGO_SECRET_KEY সেট নেই — production-এ বাধ্যতামূলক।")

ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
# Production-এ:
# ALLOWED_HOSTS = ["sb.smeolbd.com", "www.sb.smeolbd.com", "smeolbd.com", "www.smeolbd.com"]

CSRF_TRUSTED_ORIGINS = []  # production-এ যোগ করুন: ["https://sb.smeolbd.com"]


# ═══════════════════════════════════════════════════════════════════════
# 3. APPS
# ═══════════════════════════════════════════════════════════════════════
INSTALLED_APPS = [
    # Django built-in
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",

    # Third-party
    "django_extensions",
    "widget_tweaks",

    # Project apps
    "account",
    "bills",
    "seedbed",
    "land",
    "invoice",
    "investment",
    "dashboard",
    "common",
    "bank",
    "seedbuyer.apps.SeedbuyerConfig",
    "product",
    "seeddealer",
    "shareholder",
    "worker",
    "seed_growers.apps.SeedGrowersConfig",
    "permissions",
    "pagination",
]


# ═══════════════════════════════════════════════════════════════════════
# 4. MIDDLEWARE  (ক্রম গুরুত্বপূর্ণ — বদলাবেন না)
# ═══════════════════════════════════════════════════════════════════════
MIDDLEWARE = [
    # core (সবার আগে)
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",

    # auth
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",

    # custom (auth-এর পরে)
    "account.middleware.AutoLogoutMiddleware",
    "permissions.middleware.PermissionMiddleware",

    # final
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# ═══════════════════════════════════════════════════════════════════════
# 5. URLS & TEMPLATES
# ═══════════════════════════════════════════════════════════════════════
ROOT_URLCONF = "seedproduction.urls"
WSGI_APPLICATION = "seedproduction.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "account.context_processors.company_byear",
            ],
        },
    },
]


# ═══════════════════════════════════════════════════════════════════════
# 6. CACHE
# ═══════════════════════════════════════════════════════════════════════
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "unique-snowflake",
    }
}


# ═══════════════════════════════════════════════════════════════════════
# 7. DATABASE  (PostgreSQL via .env)
# ═══════════════════════════════════════════════════════════════════════
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME":     os.getenv("DB_NAME"),
        "USER":     os.getenv("DB_USER"),
        "PASSWORD": os.getenv("DB_PASSWORD"),
        "HOST":     os.getenv("DB_HOST", "localhost"),
        "PORT":     os.getenv("DB_PORT", "5432"),
    }
}

# .env-এ DB config না থাকলে চুপচাপ fail না করে সতর্ক করুন
_missing_db = [k for k in ("DB_NAME", "DB_USER", "DB_PASSWORD") if not os.getenv(k)]
if _missing_db:
    warnings.warn(
        f"Database config অসম্পূর্ণ — .env-এ এই variable সেট করুন: {', '.join(_missing_db)}",
        RuntimeWarning, stacklevel=2,
    )


# ═══════════════════════════════════════════════════════════════════════
# 8. AUTH / LOGIN
# ═══════════════════════════════════════════════════════════════════════
LOGIN_URL           = "/login/"
LOGIN_REDIRECT_URL  = "/permissions/dashboard/"   # ✅ একবারই রাখুন
LOGOUT_REDIRECT_URL = "/login/"

PERMISSION_EXEMPT_PREFIXES = (
    "/admin/",
    "/static/",
    "/media/",
    "/login/",
    "/logout/",
)


# ═══════════════════════════════════════════════════════════════════════
# 9. SESSION
# ═══════════════════════════════════════════════════════════════════════
SESSION_COOKIE_AGE            = 600        # 10 মিনিট
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_SAVE_EVERY_REQUEST    = True         # active user-এর session রিফ্রেশ
SESSION_ENGINE                = "django.contrib.sessions.backends.db"

SESSION_COOKIE_SECURE   = False              # ✅ production-এ (HTTPS) True করুন
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

SESSION_TIMEOUT_MESSAGE = (
    "Your session has expired due to inactivity. Please log in again to continue."
)


# ═══════════════════════════════════════════════════════════════════════
# 10. I18N / TZ
# ═══════════════════════════════════════════════════════════════════════
LANGUAGE_CODE = "en-us"
TIME_ZONE     = "Asia/Dhaka"
USE_I18N      = True
USE_TZ        = True


# ═══════════════════════════════════════════════════════════════════════
# 11. STATIC & MEDIA
# ═══════════════════════════════════════════════════════════════════════
STATIC_URL       = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT      = BASE_DIR / "staticfiles"      # collectstatic এর জন্য

MEDIA_URL  = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ═══════════════════════════════════════════════════════════════════════
# 12. MESSAGES
# ═══════════════════════════════════════════════════════════════════════
MESSAGE_TAGS = {
    messages.DEBUG:   "alert-secondary",
    messages.INFO:    "alert-info",
    messages.SUCCESS: "alert-success",
    messages.WARNING: "alert-warning",
    messages.ERROR:   "alert-danger",
}


# ═══════════════════════════════════════════════════════════════════════
# 13. EMAIL
# ═══════════════════════════════════════════════════════════════════════
EMAIL_BACKEND       = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST          = "smtp.gmail.com"
EMAIL_PORT          = 587
EMAIL_USE_TLS       = True
EMAIL_TIMEOUT       = 10                      # সেকেন্ড — SMTP hang প্রতিরোধ

EMAIL_HOST_USER     = os.getenv("EMAIL_HOST_USER", "akramhybrid2004@gmail.com")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")

DEFAULT_FROM_EMAIL  = "CgBill Notifier <akramhybrid2004@gmail.com>"
NOTIFICATION_EMAIL  = os.getenv("NOTIFICATION_EMAIL", "saf72akram@gmail.com")

if not EMAIL_HOST_PASSWORD:
    warnings.warn(
        "EMAIL_HOST_PASSWORD সেট নেই — SBCBill email কাজ করবে না! "
        ".env-এ EMAIL_HOST_PASSWORD (Gmail App Password, 16 অক্ষর) দিন।",
        RuntimeWarning, stacklevel=2,
    )


# ═══════════════════════════════════════════════════════════════════════
# 14. BULK SMS
# ═══════════════════════════════════════════════════════════════════════
BULKSMS_API_KEY   = os.getenv("BULKSMS_API_KEY", "")
BULKSMS_SENDER_ID = os.getenv("BULKSMS_SENDER_ID", "8809617611063")
BULKSMS_API_URL   = "http://bulksmsbd.net/api/smsapi"

if not BULKSMS_API_KEY:
    warnings.warn(
        "BULKSMS_API_KEY সেট নেই — SMS feature কাজ করবে না।",
        RuntimeWarning, stacklevel=2,
    )


# ═══════════════════════════════════════════════════════════════════════
# 15. LOGGING  (Windows-safe, no request spam)
# ═══════════════════════════════════════════════════════════════════════
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[{asctime}] {levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "file": {
            "level": "INFO",
            # ✅ Windows-এ নিরাপদ: rotation নেই
            "class": "logging.FileHandler",
            "filename": LOG_DIR / "messages.log",
            "formatter": "verbose",
            "delay": True,              # প্রথম log-এ ফাইল খুলবে
            "encoding": "utf-8",        # বাংলা/emoji safe
        },
        "console": {
            "level": "INFO",
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "loggers": {
        "django": {
            "handlers": ["file", "console"],
            "level": "INFO",
            "propagate": True,
        },

        # ─────────────────────────────────────────────────────────────
        # ✅ নতুন #1 — প্রতি HTTP request আর log হবে না
        # ─────────────────────────────────────────────────────────────
        "django.server": {
            "handlers": ["file"],
            "level": "WARNING",
            "propagate": False,
        },

        # ─────────────────────────────────────────────────────────────
        # ✅ নতুন #2 — "Watching for file changes" লাইনও বন্ধ
        # ─────────────────────────────────────────────────────────────
        "django.utils.autoreload": {
            "handlers": ["file"],
            "level": "WARNING",
            "propagate": False,
        },

        # custom app loggers (SBCBill signal এগুলোতেই log করে)
        "seedbuyer":    {"handlers": ["file", "console"], "level": "INFO", "propagate": False},
        "permissions":  {"handlers": ["file", "console"], "level": "INFO", "propagate": False},
        "account":      {"handlers": ["file", "console"], "level": "INFO", "propagate": False},
    },
}


# ═══════════════════════════════════════════════════════════════════════
# 16. CUSTOM APP SETTINGS
# ═══════════════════════════════════════════════════════════════════════
ATTENDANCE_LOCK_TIME  = time(9, 0)
DANGEROUS_TOOLS_PIN   = os.getenv("DANGEROUS_TOOLS_PIN", "4545")


# ═══════════════════════════════════════════════════════════════════════
# 17. MATPLOTLIB
# ═══════════════════════════════════════════════════════════════════════
plt.rcParams["figure.dpi"]   = 100
plt.rcParams["savefig.dpi"]  = 100
plt.rcParams["figure.figsize"] = (10, 6)



"""
19/10/2026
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
LOGIN_URL = "/login/"

# Login সফল হলে কোথায় যাবে
LOGIN_REDIRECT_URL = "/"

# Logout হলে কোথায় যাবে ← এটা যোগ করুন
LOGOUT_REDIRECT_URL = "/login/"



LOGIN_REDIRECT_URL = '/permissions/dashboard/'

PERMISSION_EXEMPT_PREFIXES = (
    "/admin/",
    "/static/",
    "/media/",
    "/login/",
    "/logout/",
)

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
    'seedbuyer.apps.SeedbuyerConfig',
    'product',
    'seeddealer',
    'shareholder',
    'worker',
    'seed_growers.apps.SeedGrowersConfig', 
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

# settings.py  (উপরে)
import os


# ═══════════════════════════════════════════════════════════
# EMAIL
# ═══════════════════════════════════════════════════════════
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 10                                  # ✅ যোগ হলো

EMAIL_HOST_USER = 'akramhybrid2004@gmail.com'
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")

DEFAULT_FROM_EMAIL = 'CgBill Notifier <akramhybrid2004@gmail.com>'
NOTIFICATION_EMAIL = 'saf72akram@gmail.com'

# ✅ startup-এ loud warning
if not EMAIL_HOST_PASSWORD:
    import warnings
    warnings.warn(
        "EMAIL_HOST_PASSWORD সেট নেই — SBCBill email কাজ করবে না!",
        RuntimeWarning, stacklevel=2,
    )

#========================================================================
# Bulk SMS Configuration
#========================================================================
BULKSMS_API_KEY = "i7GwGSoB6oAXtkPwRZIC"
BULKSMS_SENDER_ID = "8809617611063"   # ✅ Sender ID যোগ করা হলো
BULKSMS_API_URL = "http://bulksmsbd.net/api/smsapi"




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
"""