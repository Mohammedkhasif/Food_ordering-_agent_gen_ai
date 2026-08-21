"""Cache factory resolving active caching provider."""

import os
from cache.base import BaseCache
from cache.memory_cache import MemoryCache
from cache.redis_cache import RedisCache

_cache_instance: BaseCache | None = None


def get_cache() -> BaseCache:
    """Returns singleton cache instance (Redis if REDIS_URL configured, else MemoryCache)."""
    global _cache_instance
    if _cache_instance is None:
        redis_url = os.getenv("REDIS_URL")
        if redis_url:
            try:
                _cache_instance = RedisCache(redis_url=redis_url)
            except Exception:
                _cache_instance = MemoryCache()
        else:
            _cache_instance = MemoryCache()
    return _cache_instance
