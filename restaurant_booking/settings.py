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

ALLOWED_HOSTS = parse_csv_env("DJANGO_ALLOWED_HOSTS", default="127.0.0.1,localhost")

CSRF_TRUSTED_ORIGINS = parse_csv_env(
    "DJANGO_CSRF_TRUSTED_ORIGINS",
    default="",
    strip_trailing_slash=True,
)
_app_url = os.environ.get("APP_URL", "").strip().rstrip("/")
if _app_url.startswith(("http://", "https://")) and _app_url not in CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS.append(_app_url)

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
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# Production-hardened defaults whenever DEBUG is False (outside Django's HTTP test client).
if not DEBUG and not RUNNING_TESTS:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"

# Support embedded preview iframes only when explicitly enabled via environment variable.
if parse_bool_env("DJANGO_ALLOW_IFRAME_PREVIEW", default=False):
    MIDDLEWARE.remove("django.middleware.clickjacking.XFrameOptionsMiddleware")
    SESSION_COOKIE_SAMESITE = "None"
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SAMESITE = "None"
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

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

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Authentication redirects for the custom protected administrator dashboard.
LOGIN_URL = "reservations:admin_login"
LOGIN_REDIRECT_URL = "reservations:admin_dashboard"
LOGOUT_REDIRECT_URL = "reservations:home"
