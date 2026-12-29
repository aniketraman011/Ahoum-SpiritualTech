"""
Local development settings for running without Docker (SQLite + LocMemCache + eager Celery).
Loads root `.env` automatically for Google OAuth / Razorpay keys without affecting Docker settings.
Docker Compose uses `config.settings` with PostgreSQL, Redis, MinIO, Celery, and Mailpit.
"""

import os
from pathlib import Path

ROOT_ENV_PATH = Path(__file__).resolve().parent.parent.parent / ".env"


def _load_dotenv(env_path):
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)


# Local-dev overrides take precedence over Docker hostnames inside `.env`
os.environ["DEBUG"] = "true"
os.environ["USE_S3_STORAGE"] = "false"
os.environ["FRONTEND_URL"] = "http://localhost:3000"
os.environ["SITE_URL"] = "http://localhost:8000"
os.environ["CORS_ALLOWED_ORIGINS"] = (
    "http://localhost:3000,http://127.0.0.1:3000,http://localhost,http://127.0.0.1"
)
os.environ["CSRF_TRUSTED_ORIGINS"] = (
    "http://localhost:3000,http://127.0.0.1:3000,http://localhost,http://127.0.0.1"
)
os.environ["EMAIL_BACKEND"] = "django.core.mail.backends.console.EmailBackend"
os.environ.setdefault("GOOGLE_OAUTH_REDIRECT_URI", "http://localhost:8000/api/auth/google/callback/")

_load_dotenv(ROOT_ENV_PATH)

from .settings import *  # noqa: E402, F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",  # noqa: F405
    }
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "ahoum-local-cache",
    }
}

CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = False
COOKIE_SECURE = False
COOKIE_SAMESITE = "Lax"
REFRESH_COOKIE_PATH = "/api/auth/"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "*"]
