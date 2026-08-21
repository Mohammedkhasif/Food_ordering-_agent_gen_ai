"""Redis cache implementation for production environments."""

import json
import logging
from typing import Any
from cache.base import BaseCache

logger = logging.getLogger(__name__)


class RedisCache(BaseCache):
    """Production Redis caching client."""

    def __init__(self, redis_url: str = "redis://localhost:6379/0"):
        import redis
        self.client = redis.Redis.from_url(redis_url, decode_responses=True)

    def get(self, key: str) -> Any | None:
        try:
            val = self.client.get(key)
            if val is None:
                return None
            return json.loads(val)
        except Exception as e:
            logger.warning("Redis get error for key %s: %s", key, e)
            return None

    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> bool:
        try:
            payload = json.dumps(value)
            if ttl_seconds > 0:
                self.client.setex(key, ttl_seconds, payload)
            else:
                self.client.set(key, payload)
            return True
        except Exception as e:
            logger.warning("Redis set error for key %s: %s", key, e)
            return False

    def delete(self, key: str) -> bool:
        try:
            return bool(self.client.delete(key))
        except Exception as e:
            logger.warning("Redis delete error for key %s: %s", key, e)
            return False

    def clear(self) -> bool:
        try:
            self.client.flushdb()
            return True
        except Exception as e:
            logger.warning("Redis clear error: %s", e)
            return False
