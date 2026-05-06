from __future__ import annotations

from app.core.config import get_settings
from app.core.limits import get_llm_semaphore
from app.core.prompts import build_answer_prompt
from app.core.types import RetrievedChunk
from app.services.llm.client import OllamaClient


class AnswerGenerator:
    def __init__(self, client: OllamaClient) -> None:
        self._client = client
        self._settings = get_settings()

    async def generate(self, question: str, chunks: list[RetrievedChunk]) -> str:
        prompt = build_answer_prompt(question, chunks[: self._settings.prompt_top_chunks])
        semaphore = get_llm_semaphore()
        async with semaphore:
            return await self._client.generate(self._settings.answer_model, prompt)
