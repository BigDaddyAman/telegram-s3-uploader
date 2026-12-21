import asyncio
from time import monotonic

from pyrogram.errors import FloodPremiumWait, FloodWait


class TelegramMessages:
    def __init__(self):
        self._lock = asyncio.Lock()
        self._retry_at = 0.0

    async def send(self, action, *args, **kwargs):
        while True:
            async with self._lock:
                if monotonic() >= self._retry_at:
                    sent, result = await self._attempt(action, *args, **kwargs)
                    if sent:
                        return result
                delay = self._retry_at - monotonic()
            await asyncio.sleep(max(0, delay))

    async def try_send(self, action, *args, **kwargs) -> bool:
        if self._lock.locked() or monotonic() < self._retry_at:
            return False
        async with self._lock:
            if monotonic() < self._retry_at:
                return False
            sent, _ = await self._attempt(action, *args, **kwargs)
            return sent

    async def _attempt(self, action, *args, **kwargs):
        try:
            return True, await action(*args, **kwargs)
        except (FloodWait, FloodPremiumWait) as exc:
            self._retry_at = monotonic() + max(1, exc.value)
            return False, None
