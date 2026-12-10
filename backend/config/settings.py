"""Bizzangu Operations Platform settings.

Configuration comes from environment variables (see .env.example).
PostgreSQL is used when DATABASE_URL-style variables are set; SQLite is a
local-development fallback only.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in ("1", "true", "yes", "on")


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-insecure-key-change-me")
# Off unless explicitly turned on, so a forgotten setting can never expose debug pages in production.
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]
CSRF_TRUSTED_ORIGINS = [o for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o]

# Public base URL of this platform, used to build OAuth redirect URLs.
PLATFORM_BASE_URL = os.environ.get("PLATFORM_BASE_URL", "http://localhost:8000")
# Where the Next.js app lives; OAuth callbacks redirect back here.
FRONTEND_BASE_URL = os.environ.get("FRONTEND_BASE_URL", "http://localhost:3000")

# Fernet key used to encrypt marketplace tokens at rest. REQUIRED in production.
FIELD_ENCRYPTION_KEY = os.environ.get("FIELD_ENCRYPTION_KEY", "")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "django_filters",
    "apps.core",
    "apps.accounts",
    "apps.clients",
    "apps.suppliers",
    "apps.products",
    "apps.orders",
    "apps.connect",
    "apps.dashboard",
    "apps.storefront",
    "apps.enquiries",
    "apps.support",
    "apps.finance",
    "apps.sourcing",
    "apps.cms",
    "apps.procurement",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.core.middleware.RequestContextMiddleware",
    "apps.accounts.middleware.TwoFactorEnforcementMiddleware",
    "apps.accounts.middleware.AdminAccessMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

if os.environ.get("POSTGRES_DB"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ["POSTGRES_DB"],
            "USER": os.environ.get("POSTGRES_USER", "bizzangu"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
            "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
            "CONN_MAX_AGE": 60,
        }
    }
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-gb"
TIME_ZONE = "Africa/Nairobi"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", BASE_DIR / "media"))
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.StandardPagination",
    "PAGE_SIZE": 50,
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.UserRateThrottle"],
    # Rate limits key on the client IP. Caddy is the one proxy in front and it replaces any
    # X-Forwarded-For sent by the client, so only its last entry can be trusted. Without this,
    # a client could send a different fake X-Forwarded-For on every request and dodge the limits.
    "NUM_PROXIES": int(os.environ.get("TRUSTED_PROXY_COUNT", "1")),
    "DEFAULT_THROTTLE_RATES": {"user": "2000/hour", "login": os.environ.get("LOGIN_RATE", "10/minute"), "password_reset": "5/hour", "password_reset_confirm": "20/hour", "public_form": "10/hour",
                               "checkout": "30/hour", "tracking": "60/hour"},
}

# Session / cookie security (session-based auth for the Next.js frontend).
# --- Sign-in protection ---
TRUSTED_PROXY_COUNT = int(os.environ.get("TRUSTED_PROXY_COUNT", "1"))
LOGIN_LOCKOUT_ATTEMPTS = int(os.environ.get("LOGIN_LOCKOUT_ATTEMPTS", "10"))   # failed tries per account…
LOGIN_LOCKOUT_MINUTES = int(os.environ.get("LOGIN_LOCKOUT_MINUTES", "15"))     # …before it is paused this long
STAFF_SESSION_HOURS = int(os.environ.get("STAFF_SESSION_HOURS", "12"))         # staff are signed out after this
# Django admin: password-only admin sign-in is off; staff sign in through the app (with two-factor)
# and then open /admin. ADMIN_ALLOWED_IPS (comma-separated IPs or ranges) hides /admin from everyone else.
ADMIN_PASSWORD_LOGIN = env_bool("ADMIN_PASSWORD_LOGIN", False)
ADMIN_ALLOWED_IPS = [i.strip() for i in os.environ.get("ADMIN_ALLOWED_IPS", "").split(",") if i.strip()]

# Shared by all Gunicorn workers (rate limits must count across workers).
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "bizzangu_cache",
    }
}

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# --- Public URLs of the three systems (used in emails and payment callbacks) ---
SITE_URL = os.environ.get("SITE_URL", "http://localhost:3000")
STORE_URL = os.environ.get("STORE_URL", "http://localhost:3000/store")
APP_URL = os.environ.get("APP_URL", "http://localhost:3000/app")

# --- Retail store (System 2) ---
STORE_CLIENT_CODE = os.environ.get("STORE_CLIENT_CODE", "BZ-INTERNAL")
STORE_CURRENCY = os.environ.get("STORE_CURRENCY", "USD")
STORE_FLAT_SHIPPING = os.environ.get("STORE_FLAT_SHIPPING", "4.99")
STORE_FREE_SHIPPING_OVER = os.environ.get("STORE_FREE_SHIPPING_OVER", "50.00")
# Simulated checkout creates orders without taking payment. Never enable in production.
STORE_SIMULATED_CHECKOUT = env_bool("STORE_SIMULATED_CHECKOUT", False)
# Show products flagged is_demo in the public store (development only).
STORE_SHOW_DEMO = env_bool("STORE_SHOW_DEMO", False)

# --- Paystack ---
PAYSTACK_SECRET_KEY = os.environ.get("PAYSTACK_SECRET_KEY", "")
PAYSTACK_PUBLIC_KEY = os.environ.get("PAYSTACK_PUBLIC_KEY", "")
PAYSTACK_API_BASE = "https://api.paystack.co"

# --- Email ---
EMAIL_BACKEND = os.environ.get("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = os.environ.get("EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "Bizzangu <no-reply@localhost>")
ENQUIRY_NOTIFY_EMAILS = [e for e in os.environ.get("ENQUIRY_NOTIFY_EMAILS", "").split(",") if e]

# --- Automatic supplier purchasing ---
# Master switch. Each supplier connection also has its own "automatic ordering" switch (off by default).
PROCUREMENT_AUTO = env_bool("PROCUREMENT_AUTO", True)
# Minimum profit (in the store currency) an order must leave after supplier cost, or it waits for review.
PROCUREMENT_MIN_MARGIN = os.environ.get("PROCUREMENT_MIN_MARGIN", "1.00")
# Exchange rates for comparing supplier and customer currencies, e.g. {"EUR_USD": "1.08"}.
import json as _json  # noqa: E402

PROCUREMENT_FX_RATES = _json.loads(os.environ.get("PROCUREMENT_FX_RATES", "{}") or "{}")
PROCUREMENT_ALERT_EMAILS = [e for e in os.environ.get("PROCUREMENT_ALERT_EMAILS", "").split(",") if e]

# --- Background worker ---
SYNC_INTERVAL_MINUTES = int(os.environ.get("SYNC_INTERVAL_MINUTES", "15"))

# --- Marketplace application credentials (Bizzangu's own app registrations) ---
# These identify the Bizzangu application. Each client's account tokens are
# stored per connection, encrypted, never here.
MARKETPLACES = {
    "ebay": {
        "environment": os.environ.get("EBAY_ENV", "sandbox"),  # sandbox | production
        "client_id": os.environ.get("EBAY_CLIENT_ID", ""),
        "client_secret": os.environ.get("EBAY_CLIENT_SECRET", ""),
        "ru_name": os.environ.get("EBAY_RU_NAME", ""),  # eBay's redirect URL name
        "scopes": [
            "https://api.ebay.com/oauth/api_scope",
            "https://api.ebay.com/oauth/api_scope/sell.inventory",
            "https://api.ebay.com/oauth/api_scope/sell.fulfillment",
            "https://api.ebay.com/oauth/api_scope/sell.account.readonly",
            "https://api.ebay.com/oauth/api_scope/commerce.identity.readonly",
        ],
        "verification_token": os.environ.get("EBAY_VERIFICATION_TOKEN", ""),
    },
    "amazon": {
        "application_id": os.environ.get("AMAZON_APP_ID", ""),
        "client_id": os.environ.get("AMAZON_LWA_CLIENT_ID", ""),
        "client_secret": os.environ.get("AMAZON_LWA_CLIENT_SECRET", ""),
        "seller_central_url": os.environ.get("AMAZON_SELLER_CENTRAL_URL", "https://sellercentral.amazon.com"),
        "api_endpoint": os.environ.get("AMAZON_SPAPI_ENDPOINT", "https://sellingpartnerapi-na.amazon.com"),
        "marketplace_ids": [m for m in os.environ.get("AMAZON_MARKETPLACE_IDS", "ATVPDKIKX0DER").split(",") if m],
        "draft_app": env_bool("AMAZON_DRAFT_APP", True),
    },
    "woocommerce": {"app_name": "Bizzangu"},
    "shopify": {
        "api_key": os.environ.get("SHOPIFY_API_KEY", ""),
        "api_secret": os.environ.get("SHOPIFY_API_SECRET", ""),
        "api_version": os.environ.get("SHOPIFY_API_VERSION", "2025-01"),
        "scopes": os.environ.get("SHOPIFY_SCOPES", "read_orders,read_products,read_inventory"),
    },
    "aliexpress": {
        "app_key": os.environ.get("ALIEXPRESS_APP_KEY", ""),
        "app_secret": os.environ.get("ALIEXPRESS_APP_SECRET", ""),
    },
    "alibaba": {
        "app_key": os.environ.get("ALIBABA_APP_KEY", ""),
        "app_secret": os.environ.get("ALIBABA_APP_SECRET", ""),
    },
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"bizzangu": {"handlers": ["console"], "level": os.environ.get("LOG_LEVEL", "INFO")}},
}


# --- Production safety checks (run last, after every setting is defined) ---
if not DEBUG:
    if not FIELD_ENCRYPTION_KEY:
        raise RuntimeError("FIELD_ENCRYPTION_KEY must be set when DJANGO_DEBUG is off.")
    if STORE_SIMULATED_CHECKOUT or STORE_SHOW_DEMO:
        raise RuntimeError("STORE_SIMULATED_CHECKOUT and STORE_SHOW_DEMO must be off when DJANGO_DEBUG is off.")
    if SECRET_KEY.startswith("dev-only"):
        raise RuntimeError("DJANGO_SECRET_KEY must be set when DJANGO_DEBUG is off.")
PASSWORD_RESET_TIMEOUT = 60 * 60 * 24 * 3
