from __future__ import annotations

from app.core.types import RetrievedChunk


SYSTEM_PROMPT = """
Ты помощник по налоговым и бухгалтерским вопросам Казахстана.
Отвечай только на основе переданных фрагментов.
Не выдумывай нормы, исключения, ставки, сроки или штрафы.
Если данных недостаточно, прямо скажи об этом.
Каждое существенное утверждение должно быть подкреплено ссылкой на источник.
""".strip()


def build_answer_prompt(question: str, chunks: list[RetrievedChunk]) -> str:
    evidence_parts: list[str] = []
    for chunk in chunks:
        article = f" | {chunk.article_reference}" if chunk.article_reference else ""
        page = f" | стр. {chunk.page_number}" if chunk.page_number else ""
        evidence_parts.append(
            f"[Источник: {chunk.title}{article}{page}]\n{chunk.text}"
        )
    evidence = "\n\n".join(evidence_parts)
    return f"{SYSTEM_PROMPT}\n\nВопрос:\n{question}\n\nФрагменты:\n{evidence}\n\nОтвет:"
