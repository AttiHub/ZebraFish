import json
import logging

import redis
from flask import current_app

logger = logging.getLogger(__name__)

_redis_client = None


def _get_redis():
    global _redis_client
    if _redis_client is None:
        try:
            _redis_client = redis.from_url(current_app.config["REDIS_URL"])
            _redis_client.ping()
        except Exception as e:
            logger.warning(f"Redis not available, caching disabled: {e}")
            _redis_client = None
    return _redis_client


def get_cached_result(key):
    client = _get_redis()
    if not client:
        return None

    try:
        data = client.get(key)
        if data:
            return json.loads(data)
    except Exception as e:
        logger.warning(f"Cache read error: {e}")
    return None


def set_cached_result(key, value, ttl=3600):
    client = _get_redis()
    if not client:
        return

    try:
        serialized = json.dumps(value, default=str)
        client.setex(key, ttl, serialized)
    except Exception as e:
        logger.warning(f"Cache write error: {e}")


def invalidate_cache(pattern):
    client = _get_redis()
    if not client:
        return

    try:
        keys = client.keys(pattern)
        if keys:
            client.delete(*keys)
    except Exception as e:
        logger.warning(f"Cache invalidation error: {e}")
