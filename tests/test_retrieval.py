from __future__ import annotations

from app.services.ingest.classifier import classify_source


def test_classifier_fallback_for_labor_text() -> None:
    category = classify_source("unknown_source", "Трудовой договор и работник")
    assert category.value == "labor_code"
