"""Background job queue dispatcher with ThreadPool / Redis support."""

import os
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Any

logger = logging.getLogger("jobs_queue")

# Development in-process thread pool
_thread_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="food_bg_worker")


class JobQueue:
    """Dispatches tasks asynchronously without blocking HTTP request threads."""

    def __init__(self):
        self.redis_url = os.getenv("REDIS_URL")
        self._redis = None
        if self.redis_url:
            try:
                import redis
                self._redis = redis.Redis.from_url(self.redis_url, decode_responses=True)
            except Exception as e:
                logger.warning("Redis queue unavailable, falling back to ThreadPool: %s", e)

    def enqueue(self, func: Callable, *args, **kwargs) -> None:
        """Enqueues task for background execution."""
        if self._redis:
            try:
                payload = json.dumps({
                    "task": func.__name__,
                    "args": args,
                    "kwargs": kwargs,
                })
                self._redis.lpush("jobs:default", payload)
                return
            except Exception as e:
                logger.warning("Failed to enqueue to Redis, falling back to ThreadPool: %s", e)

        # In-process fallback
        _thread_pool.submit(func, *args, **kwargs)


# Global queue singleton
job_queue = JobQueue()
