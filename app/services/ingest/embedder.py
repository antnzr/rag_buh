from __future__ import annotations

import logging
from collections.abc import Sequence

from app.services.llm.client import OllamaClient

LOGGER = logging.getLogger(__name__)


class EmbeddingService:
    def __init__(
        self,
        client: OllamaClient,
        model: str,
        dimensions: int,
        batch_size: int = 8,
        max_chars: int = 4000,
    ) -> None:
        self._client = client
        self._model = model
        self._dimensions = dimensions
        self._batch_size = batch_size
        self._max_chars = max_chars

    async def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        sanitized = [self._sanitize_text(text) for text in texts]
        results: list[list[float]] = []
        for start in range(0, len(sanitized), self._batch_size):
            batch = sanitized[start : start + self._batch_size]
            results.extend(await self._client.embed(self._model, batch, dimensions=self._dimensions))
        return results

    async def embed_texts_best_effort(self, texts: Sequence[str]) -> list[tuple[int, list[float]]]:
        sanitized = [self._sanitize_text(text) for text in texts]
        try:
            indexed_results: list[tuple[int, list[float]]] = []
            for start in range(0, len(sanitized), self._batch_size):
                batch = sanitized[start : start + self._batch_size]
                embeddings = await self._client.embed(self._model, batch, dimensions=self._dimensions)
                indexed_results.extend((start + offset, embedding) for offset, embedding in enumerate(embeddings))
            return indexed_results
        except RuntimeError:
            LOGGER.warning("Batch embedding failed for model %s; falling back to per-chunk embedding", self._model)

        results: list[tuple[int, list[float]]] = []
        for index, text in enumerate(sanitized):
            if not text.strip():
                continue
            try:
                [embedding] = await self._client.embed(self._model, [text], dimensions=self._dimensions)
                results.append((index, embedding))
            except RuntimeError as exc:
                LOGGER.warning("Skipping chunk %s during embedding: %s", index, exc)
        return results

    def _sanitize_text(self, text: str) -> str:
        sanitized = text.replace("\x00", " ").replace("\ufeff", " ").strip()
        return sanitized[: self._max_chars]
