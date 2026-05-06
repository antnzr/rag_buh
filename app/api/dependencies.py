from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings, get_settings
from app.services.ingest.embedder import EmbeddingService
from app.services.llm.answer_generator import AnswerGenerator
from app.services.llm.client import OllamaClient


@dataclass(frozen=True, slots=True)
class QueryServices:
    settings: Settings
    embedding_service: EmbeddingService
    answer_generator: AnswerGenerator


@dataclass(frozen=True, slots=True)
class IngestServices:
    settings: Settings
    embedding_service: EmbeddingService


def get_query_services() -> QueryServices:
    settings = get_settings()
    client = OllamaClient(settings.ollama_base_url, timeout_seconds=settings.ollama_timeout_seconds)
    embedding_service = EmbeddingService(
        client,
        settings.embed_model,
        settings.vector_dimensions,
        batch_size=settings.embed_batch_size,
        max_chars=settings.embed_max_chars,
    )
    answer_generator = AnswerGenerator(client)
    return QueryServices(
        settings=settings,
        embedding_service=embedding_service,
        answer_generator=answer_generator,
    )


def get_ingest_embedding_service() -> IngestServices:
    settings = get_settings()
    client = OllamaClient(settings.ollama_base_url, timeout_seconds=settings.ollama_timeout_seconds)
    embedding_service = EmbeddingService(
        client,
        settings.embed_model,
        settings.vector_dimensions,
        batch_size=settings.embed_batch_size,
        max_chars=settings.embed_max_chars,
    )
    return IngestServices(settings=settings, embedding_service=embedding_service)
