import json
import logging
import time
from typing import Optional, Any
from pydantic import BaseModel
from app.config.settings import settings

logger = logging.getLogger(__name__)


class CacheManager:
    def __init__(self):
        self.redis_url = settings.REDIS_URL
        self.client = None
        self.is_connected = False
        self._last_ping_attempt = 0.0
        self._ping_retry_seconds = 30.0
        self._local_cache = {}  # In-memory fallback dictionary if Redis is offline

        try:
            import redis.asyncio as aioredis
            self.client = aioredis.from_url(
                self.redis_url, 
                encoding="utf-8", 
                decode_responses=True,
                socket_timeout=2.0  # Avoid blocking server if Redis is missing
            )
            logger.info("Connecting to Redis Cache Layer...")
        except ImportError:
            logger.warning("Redis python package not installed. Using local memory cache.")
        except Exception as e:
            logger.error(f"Redis initialization failed: {str(e)}. Using local memory cache.")

    async def ping(self) -> bool:
        """Pings the cache layer to verify operational state."""
        if not self.client:
            return False
        now = time.monotonic()
        if not self.is_connected and now - self._last_ping_attempt < self._ping_retry_seconds:
            return False
        self._last_ping_attempt = now
        try:
            await self.client.ping()
            self.is_connected = True
            return True
        except Exception:
            self.is_connected = False
            return False

    async def get(self, key: str) -> Optional[str]:
        """Retrieves item from Cache."""
        # Active check
        if not self.is_connected:
            await self.ping()

        if self.is_connected and self.client:
            try:
                return await self.client.get(key)
            except Exception as e:
                logger.error(f"Failed to read from Redis cache: {str(e)}")
        
        # Fallback local read
        return self._local_cache.get(key)

    async def set(self, key: str, value: Any, expire_seconds: int = 3600) -> bool:
        """Saves item in Cache with TTL expiration."""
        # Active check
        if not self.is_connected:
            await self.ping()

        string_val = value if isinstance(value, str) else json.dumps(self._json_safe(value))

        if self.is_connected and self.client:
            try:
                await self.client.set(key, string_val, ex=expire_seconds)
                return True
            except Exception as e:
                logger.error(f"Failed to write to Redis cache: {str(e)}")
        
        # Fallback local write
        self._local_cache[key] = string_val
        return True

    def _json_safe(self, value: Any) -> Any:
        if isinstance(value, BaseModel):
            return value.model_dump(mode="json")
        if isinstance(value, dict):
            return {str(k): self._json_safe(v) for k, v in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [self._json_safe(v) for v in value]
        return value

    async def delete(self, key: str) -> bool:
        """Evicts a key from Cache."""
        if self.is_connected and self.client:
            try:
                await self.client.delete(key)
                return True
            except Exception:
                pass
        
        if key in self._local_cache:
            del self._local_cache[key]
            return True
        return False

    async def close(self):
        if self.client:
            await self.client.close()


# Instantiate global cache manager
cache_manager = CacheManager()
