import json
import hashlib
from typing import Optional, Any, Union
from datetime import timedelta
import redis.asyncio as redis
from redis.asyncio import Redis
from functools import wraps
import asyncio

from app.core.config import get_settings

settings = get_settings()


class CacheService:
    """Redis-based caching service with fallback to in-memory cache."""
    
    def __init__(self):
        self.redis: Optional[Redis] = None
        self._memory_cache: dict = {}
        self._memory_cache_ttl: dict = {}
        self._cleanup_task: Optional[asyncio.Task] = None
    
    async def initialize(self):
        """Initialize Redis connection with fallback."""
        try:
            self.redis = await redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True
            )
            await self.redis.ping()
            
            # Start cleanup task for memory cache
            self._cleanup_task = asyncio.create_task(self._cleanup_memory_cache())
            
        except (redis.ConnectionError, redis.TimeoutError) as e:
            import logging
            logging.warning(f"Redis unavailable, using in-memory cache: {e}")
            self.redis = None
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        # Try Redis first
        if self.redis:
            try:
                value = await self.redis.get(key)
                if value:
                    return json.loads(value)
            except Exception:
                pass
        
        # Fallback to memory cache
        return self._get_from_memory(key)
    
    async def set(
        self, 
        key: str, 
        value: Any, 
        ttl: int = None
    ) -> None:
        """Set value in cache."""
        ttl = ttl or settings.REDIS_CACHE_TTL
        
        # Serialize value
        serialized = json.dumps(value, default=str)
        
        # Try Redis
        if self.redis:
            try:
                await self.redis.setex(key, ttl, serialized)
                return
            except Exception:
                pass
        
        # Fallback to memory
        self._set_in_memory(key, value, ttl)
    
    async def delete(self, key: str) -> None:
        """Delete key from cache."""
        if self.redis:
            try:
                await self.redis.delete(key)
            except Exception:
                pass
        
        self._memory_cache.pop(key, None)
        self._memory_cache_ttl.pop(key, None)
    
    async def invalidate_pattern(self, pattern: str) -> None:
        """Invalidate all keys matching pattern."""
        if self.redis:
            try:
                keys = await self.redis.keys(pattern)
                if keys:
                    await self.redis.delete(*keys)
            except Exception:
                pass
        
        # Memory cache pattern matching
        import re
        regex = re.compile(pattern.replace("*", ".*"))
        keys_to_delete = [k for k in self._memory_cache if regex.match(k)]
        for key in keys_to_delete:
            self._memory_cache.pop(key, None)
            self._memory_cache_ttl.pop(key, None)
    
    def _get_from_memory(self, key: str) -> Optional[Any]:
        """Get from in-memory cache with TTL check."""
        import time
        
        if key in self._memory_cache:
            ttl = self._memory_cache_ttl.get(key)
            if ttl and time.time() > ttl:
                del self._memory_cache[key]
                del self._memory_cache_ttl[key]
                return None
            return self._memory_cache[key]
        return None
    
    def _set_in_memory(self, key: str, value: Any, ttl: int) -> None:
        """Set in-memory cache with TTL."""
        import time
        
        self._memory_cache[key] = value
        self._memory_cache_ttl[key] = time.time() + ttl
    
    async def _cleanup_memory_cache(self, interval: int = 300):
        """Periodic cleanup of expired memory cache entries."""
        import time
        
        while True:
            await asyncio.sleep(interval)
            current_time = time.time()
            expired_keys = [
                k for k, ttl in self._memory_cache_ttl.items()
                if ttl and current_time > ttl
            ]
            for key in expired_keys:
                self._memory_cache.pop(key, None)
                self._memory_cache_ttl.pop(key, None)
    
    async def close(self):
        """Close connections."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
        
        if self.redis:
            await self.redis.close()


def cached(ttl: int = None, key_prefix: str = ""):
    """Decorator for caching function results."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            from app.core.dependencies import get_cache_service
            
            cache = await get_cache_service()
            
            # Generate cache key
            key_parts = [key_prefix, func.__name__]
            key_parts.extend([str(arg) for arg in args])
            key_parts.extend([f"{k}:{v}" for k, v in sorted(kwargs.items())])
            cache_key = hashlib.md5(":".join(key_parts).encode()).hexdigest()
            
            # Check cache
            cached_value = await cache.get(cache_key)
            if cached_value is not None:
                return cached_value
            
            # Execute function and cache result
            result = await func(*args, **kwargs)
            await cache.set(cache_key, result, ttl)
            
            return result
        return wrapper
    return decorator