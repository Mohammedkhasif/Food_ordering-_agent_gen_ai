"""Standalone background worker process for Redis Queue."""

import os
import json
import time
import logging
from jobs import tasks

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] (Worker) %(message)s")
logger = logging.getLogger("worker")


def run_worker():
    """Polls Redis queue and executes tasks."""
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    try:
        import redis
        client = redis.Redis.from_url(redis_url, decode_responses=True)
        logger.info("Background worker started. Listening on Redis queue 'jobs:default'...")
        while True:
            item = client.brpop("jobs:default", timeout=5)
            if item:
                _, payload_raw = item
                try:
                    payload = json.loads(payload_raw)
                    task_name = payload.get("task")
                    args = payload.get("args", [])
                    kwargs = payload.get("kwargs", {})
                    task_func = getattr(tasks, task_name, None)
                    if task_func:
                        logger.info("Executing task %s with args %s", task_name, args)
                        task_func(*args, **kwargs)
                    else:
                        logger.warning("Unknown task %s", task_name)
                except Exception as ex:
                    logger.error("Error executing background job: %s", ex)
            time.sleep(0.1)
    except Exception as e:
        logger.error("Worker process error: %s", e)


if __name__ == "__main__":
    run_worker()
