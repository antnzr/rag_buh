from __future__ import annotations

from typing import Any

import httpx


class OllamaClient:
    def __init__(self, base_url: str, timeout_seconds: float = 120.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds

    async def embed(
        self,
        model: str,
        texts: list[str],
        dimensions: int | None = None,
    ) -> list[list[float]]:
        async with httpx.AsyncClient(base_url=self._base_url, timeout=self._timeout_seconds) as client:
            try:
                payload: dict[str, Any] = {
                    "model": model,
                    "input": texts,
                }
                if dimensions is not None:
                    payload["dimensions"] = dimensions
                response = await client.post("/api/embed", json=payload)
                response.raise_for_status()
                response_payload: dict[str, Any] = response.json()
                embeddings = response_payload.get("embeddings")
                if not isinstance(embeddings, list):
                    raise RuntimeError("Ollama /api/embed returned no embeddings array.")
                return embeddings
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code != 404:
                    raise RuntimeError(
                        self._format_http_error("/api/embed", model, exc.response.status_code, exc.response.text)
                    ) from exc
            except httpx.RequestError as exc:
                raise RuntimeError(self._format_request_error("/api/embed", model, exc)) from exc

            results: list[list[float]] = []
            for text in texts:
                legacy_payload: dict[str, Any] = {"model": model, "prompt": text}
                if dimensions is not None:
                    legacy_payload["dimensions"] = dimensions
                try:
                    response = await client.post("/api/embeddings", json=legacy_payload)
                    response.raise_for_status()
                except httpx.HTTPStatusError as exc:
                    raise RuntimeError(
                        self._format_http_error(
                            "/api/embeddings",
                            model,
                            exc.response.status_code,
                            exc.response.text,
                        )
                    ) from exc
                except httpx.RequestError as exc:
                    raise RuntimeError(self._format_request_error("/api/embeddings", model, exc)) from exc

                response_payload = response.json()
                embedding = response_payload.get("embedding")
                if not isinstance(embedding, list):
                    raise RuntimeError("Ollama /api/embeddings returned no embedding vector.")
                results.append(embedding)
            return results

    async def generate(self, model: str, prompt: str) -> str:
        async with httpx.AsyncClient(base_url=self._base_url, timeout=self._timeout_seconds) as client:
            try:
                response = await client.post(
                    "/api/generate",
                    json={"model": model, "prompt": prompt, "stream": False},
                )
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise RuntimeError(
                    self._format_http_error("/api/generate", model, exc.response.status_code, exc.response.text)
                ) from exc
            except httpx.RequestError as exc:
                raise RuntimeError(self._format_request_error("/api/generate", model, exc)) from exc

            payload: dict[str, Any] = response.json()
            result = payload.get("response")
            if result is None:
                raise RuntimeError("Ollama /api/generate returned no response field.")
            return str(result).strip()

    def _format_http_error(self, endpoint: str, model: str, status_code: int, detail: str) -> str:
        return (
            f"Ollama request failed for model '{model}' via {self._base_url}{endpoint}: "
            f"{status_code} {detail.strip()}"
        )

    def _format_request_error(self, endpoint: str, model: str, exc: httpx.RequestError) -> str:
        return (
            f"Ollama request failed for model '{model}' via {self._base_url}{endpoint}: {exc}. "
            "If this is running in Docker, verify OLLAMA_BASE_URL/OLLAMA_BASE_URL_DOCKER "
            "and confirm the Ollama host is reachable from the container."
        )
