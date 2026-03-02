from __future__ import annotations

import asyncio
from collections import defaultdict

from redis.asyncio import Redis

from config import settings


class TokenManager:
    def __init__(self, redis: Redis | None):
        self.redis = redis
        self._fallback_store: dict[str, int] = defaultdict(lambda: settings.default_token_budget)
        self._lock = asyncio.Lock()

    @staticmethod
    def _key(session_id: str) -> str:
        return f"bastion:tokens:{session_id}"

    async def initialize_session(self, session_id: str) -> int:
        if self.redis:
            key = self._key(session_id)
            await self.redis.set(key, settings.default_token_budget)
            return settings.default_token_budget
        async with self._lock:
            self._fallback_store[session_id] = settings.default_token_budget
            return self._fallback_store[session_id]

    async def get_balance(self, session_id: str) -> int:
        if self.redis:
            value = await self.redis.get(self._key(session_id))
            return int(value) if value is not None else settings.default_token_budget
        async with self._lock:
            return self._fallback_store.get(session_id, settings.default_token_budget)

    async def consume(self, session_id: str, amount: int = 1) -> int:
        if self.redis:
            key = self._key(session_id)
            async with self.redis.pipeline(transaction=True) as pipe:
                while True:
                    try:
                        await pipe.watch(key)
                        current_raw = await pipe.get(key)
                        current = int(current_raw) if current_raw is not None else settings.default_token_budget
                        if current < amount:
                            await pipe.reset()
                            return -1
                        pipe.multi()
                        pipe.set(key, current - amount)
                        await pipe.execute()
                        return current - amount
                    except Exception:
                        continue
        async with self._lock:
            current = self._fallback_store.get(session_id, settings.default_token_budget)
            if current < amount:
                return -1
            self._fallback_store[session_id] = current - amount
            return self._fallback_store[session_id]
