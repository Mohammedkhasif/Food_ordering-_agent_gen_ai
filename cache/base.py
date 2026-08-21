"""Base cache interface."""

from abc import ABC, abstractmethod
from typing import Any


class BaseCache(ABC):
    """Abstract caching interface."""

    @abstractmethod
    def get(self, key: str) -> Any | None:
        """Retrieves cached value by key."""
        pass

    @abstractmethod
    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> bool:
        """Sets cached key with TTL."""
        pass

    @abstractmethod
    def delete(self, key: str) -> bool:
        """Deletes cached key."""
        pass

    @abstractmethod
    def clear(self) -> bool:
        """Clears cache."""
        pass
