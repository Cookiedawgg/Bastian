from __future__ import annotations

import asyncio
import time
from collections import defaultdict, deque

from redis.asyncio import Redis

from config import settings


class RateLimiter:
    def __init__(self, redis: Redis | None):
        self.redis = redis
        self.window_seconds = 60
        self.limit = settings.rate_limit_per_minute
        self._fallback_hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    @staticmethod
    def _key(session_id: str) -> str:
        return f"bastion:rate:{session_id}"

    async def check_and_increment(self, session_id: str) -> tuple[bool, int]:
        now = time.time()
        cutoff = now - self.window_seconds
        if self.redis:
            key = self._key(session_id)
            await self.redis.zremrangebyscore(key, 0, cutoff)
            current = await self.redis.zcard(key)
            if current >= self.limit:
                return False, 0
            await self.redis.zadd(key, {str(now): now})
            await self.redis.expire(key, self.window_seconds)
            remaining = self.limit - (current + 1)
            return True, remaining

        async with self._lock:
            bucket = self._fallback_hits[session_id]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.limit:
                return False, 0
            bucket.append(now)
            remaining = self.limit - len(bucket)
            return True, remaining

    async def remaining(self, session_id: str) -> int:
        now = time.time()
        cutoff = now - self.window_seconds
        if self.redis:
            key = self._key(session_id)
            await self.redis.zremrangebyscore(key, 0, cutoff)
            current = await self.redis.zcard(key)
            return max(0, self.limit - current)

        async with self._lock:
            bucket = self._fallback_hits[session_id]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            return max(0, self.limit - len(bucket))
