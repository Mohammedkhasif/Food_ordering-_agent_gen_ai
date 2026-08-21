"""Thread-safe In-Memory cache with TTL support for local development."""

import time
import threading
from typing import Any
from cache.base import BaseCache


class MemoryCache(BaseCache):
    """In-memory key-value store with TTL."""

    def __init__(self):
        self._store: dict[str, tuple[Any, float | None]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Any | None:
        with self._lock:
            if key not in self._store:
                return None
            val, expiry = self._store[key]
            if expiry is not None and time.time() > expiry:
                del self._store[key]
                return None
            return val

    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> bool:
        with self._lock:
            expiry = time.time() + ttl_seconds if ttl_seconds > 0 else None
            self._store[key] = (value, expiry)
            return True

    def delete(self, key: str) -> bool:
        with self._lock:
            if key in self._store:
                del self._store[key]
                return True
            return False

    def clear(self) -> bool:
        with self._lock:
            self._store.clear()
            return True
