import hashlib
import json

from django.core.cache import cache

CATALOG_VERSION_KEY = "sessions_catalog_version"
CATALOG_TTL_SECONDS = 120


def get_catalog_version():
    version = cache.get(CATALOG_VERSION_KEY)
    if version is None:
        cache.set(CATALOG_VERSION_KEY, 1, timeout=None)
        return 1
    return version


def bump_catalog_version():
    """O(1) atomic invalidation for every cached session catalog query variant."""
    try:
        cache.incr(CATALOG_VERSION_KEY)
    except ValueError:
        cache.set(CATALOG_VERSION_KEY, 2, timeout=None)


def build_catalog_cache_key(query_params):
    version = get_catalog_version()
    normalized = sorted(
        (k, sorted(v) if isinstance(v, list) else v)
        for k, v in query_params.items()
    )
    digest = hashlib.sha256(json.dumps(normalized, sort_keys=True).encode("utf-8")).hexdigest()[:24]
    return f"sessions_catalog:v{version}:{digest}"
