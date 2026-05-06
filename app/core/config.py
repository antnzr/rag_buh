from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.types import Environment


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Environment = Environment.DEV
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    database_host: str = "localhost"
    database_port: int = 5432
    database_name: str = "rag_buh"
    database_user: str = "rag_buh"
    database_password: str = "rag_buh"
    database_url: str = "postgresql+psycopg://rag_buh:rag_buh@localhost:5432/rag_buh"

    ollama_base_url: str = "http://localhost:11434"
    embed_model: str = "qwen3-embedding:0.6b"
    answer_model: str = "llama3.1:8b"
    fallback_answer_model: str = "qwen2.5:3b"

    source_files_dir: Path = Field(default_factory=lambda: Path.cwd() / "source-files")
    max_concurrent_llm_calls: int = 3

    top_k_vector: int = 20
    top_k_keyword: int = 20
    top_k_final: int = 10
    prompt_top_chunks: int = 5
    embed_batch_size: int = 8
    embed_max_chars: int = 4000
    ollama_timeout_seconds: float = 300.0

    log_level: str = "INFO"
    vector_dimensions: int = 1024

    @property
    def titles_path(self) -> Path:
        return Path.cwd() / "config" / "titles.json"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
