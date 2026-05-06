from __future__ import annotations

import asyncio
from functools import lru_cache

from app.core.config import get_settings


@lru_cache(maxsize=1)
def get_llm_semaphore() -> asyncio.Semaphore:
    return asyncio.Semaphore(get_settings().max_concurrent_llm_calls)
