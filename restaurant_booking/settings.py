"""
Django settings for the Restaurant Table Reservation System.

Configuration uses standard Django defaults with SQLite for local
development and environment variables for sensitive deployment settings.
"""

import os
from pathlib import Path
import sys

from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent
RUNNING_TESTS = "test" in sys.argv

TRUE_VALUES = {"true", "1", "yes", "on"}
FALSE_VALUES = {"false", "0", "no", "off", ""}


def _load_env_file(env_path: Path) -> None:
    """Load simple KEY=VALUE pairs from a local .env file if present."""
    if not env_path.is_file():
        return
    with env_path.open("r", encoding="utf-8") as env_file:
        for raw_line in env_file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


def parse_bool_env(name: str, default: bool = False) -> bool:
    """Parse a boolean environment variable strictly, falling back to a secure default."""
    raw_value = os.environ.get(name)
    if raw_value is None:
        return default
    normalized = raw_value.strip().lower()
    if normalized in TRUE_VALUES:
        return True
    if normalized in FALSE_VALUES:
        return False
    raise ImproperlyConfigured(
        f"Environment variable {name} must be a boolean value "
        f"(True/False, 1/0, yes/no), got {raw_value!r}."
    )


def parse_csv_env(
    name: str,
    default: str = "",
    *,
    strip_trailing_slash: bool = False,
) -> list[str]:
    """Parse a comma-separated environment variable into a clean list of strings."""
    raw_value = os.environ.get(name, default)
    items: list[str] = []
    for entry in raw_value.split(","):
        cleaned = entry.strip()
        if strip_trailing_slash:
            cleaned = cleaned.rstrip("/")
        if cleaned and cleaned not in items:
            items.append(cleaned)
    return items


def resolve_secret_key(debug: bool, running_tests: bool = False) -> str:
    """
    Read DJANGO_SECRET_KEY from the environment without hardcoding any secret in source code.

    In production (DJANGO_DEBUG=False), a missing key raises ImproperlyConfigured.
    In local development (DJANGO_DEBUG=True) or automated tests, an ephemeral key is
    generated at runtime if DJANGO_SECRET_KEY is not set.
    """
    configured_key = os.environ.get("DJANGO_SECRET_KEY", "").strip()
    if configured_key:
        return configured_key
    if debug or running_tests:
        return get_random_secret_key()
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY environment variable is required when DJANGO_DEBUG is False."
    )


_load_env_file(BASE_DIR / ".env")

# Secure default: DEBUG is False unless explicitly enabled for local development.
DEBUG = parse_bool_env("DJANGO_DEBUG", default=False)

SECRET_KEY = resolve_secret_key(debug=DEBUG, running_tests=RUNNING_TESTS)

ALLOWED_HOSTS = parse_csv_env(
    "DJANGO_ALLOWED_HOSTS",
    default="127.0.0.1,localhost" if (DEBUG or RUNNING_TESTS) else "",
)
if not DEBUG and not RUNNING_TESTS:
    if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
        raise ImproperlyConfigured(
            "DJANGO_ALLOWED_HOSTS must list explicit hostnames (no wildcards) "
            "when DJANGO_DEBUG is False."
        )

CSRF_TRUSTED_ORIGINS = parse_csv_env(
    "DJANGO_CSRF_TRUSTED_ORIGINS",
    default="",
    strip_trailing_slash=True,
)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "reservations.apps.ReservationsConfig",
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
]

# Production-hardened defaults whenever DEBUG is False (outside Django's HTTP test client).
if not DEBUG and not RUNNING_TESTS:
    SECURE_SSL_REDIRECT = parse_bool_env("DJANGO_SECURE_SSL_REDIRECT", default=True)
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_SECURE_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"
    X_FRAME_OPTIONS = "DENY"

ROOT_URLCONF = "restaurant_booking.urls"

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
            ],
        },
    },
]

WSGI_APPLICATION = "restaurant_booking.wsgi.application"
ASGI_APPLICATION = "restaurant_booking.asgi.application"

_database_url = os.environ.get("DATABASE_URL", "").strip()
_postgres_db = os.environ.get("POSTGRES_DB", "").strip()
_db_ssl_require = parse_bool_env(
    "DB_SSL_REQUIRE",
    default=not DEBUG and not RUNNING_TESTS,
)

if _database_url:
    DATABASES = {
        "default": dj_database_url.parse(
            _database_url,
            conn_max_age=int(os.environ.get("DB_CONN_MAX_AGE", "600")),
            conn_health_checks=True,
            ssl_require=_db_ssl_require,
        )
    }
elif _postgres_db:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": _postgres_db,
            "USER": os.environ.get("POSTGRES_USER", "").strip(),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
            "HOST": os.environ.get("POSTGRES_HOST", "localhost").strip(),
            "PORT": os.environ.get("POSTGRES_PORT", "5432").strip(),
            "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "600")),
            "CONN_HEALTH_CHECKS": True,
            "OPTIONS": {"sslmode": "require"} if _db_ssl_require else {},
        }
    }
elif not DEBUG and not RUNNING_TESTS:
    raise ImproperlyConfigured(
        "PostgreSQL configuration (DATABASE_URL or POSTGRES_DB) is required "
        "when DJANGO_DEBUG is False."
    )
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = os.environ.get("DJANGO_TIME_ZONE", "UTC").strip() or "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": (
            "whitenoise.storage.CompressedManifestStaticFilesStorage"
            if not DEBUG and not RUNNING_TESTS
            else "django.contrib.staticfiles.storage.StaticFilesStorage"
        ),
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Authentication redirects for the custom protected administrator dashboard.
LOGIN_URL = "reservations:admin_login"
LOGIN_REDIRECT_URL = "reservations:admin_dashboard"
LOGOUT_REDIRECT_URL = "reservations:home"

# Console logging so errors and warnings appear in deployment platform logs.
DJANGO_LOG_LEVEL = os.environ.get("DJANGO_LOG_LEVEL", "INFO").strip().upper() or "INFO"
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "[{asctime}] {levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": DJANGO_LOG_LEVEL,
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": DJANGO_LOG_LEVEL,
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
        "reservations": {
            "handlers": ["console"],
            "level": DJANGO_LOG_LEVEL,
            "propagate": False,
        },
    },
}
