from __future__ import annotations

from typing import Any


class SchemaValidationError(ValueError):
    pass


def require_keys(payload: dict[str, Any], required: list[str], context: str) -> None:
    missing = [k for k in required if k not in payload]
    if missing:
        raise SchemaValidationError(f"{context} missing required keys: {missing}")


def validate_similarity_payload(payload: dict[str, Any]) -> None:
    require_keys(payload, ["relevance_score", "rationale", "condition_adjustment"], "similarity")
    score = payload["relevance_score"]
    if not isinstance(score, (int, float)) or not (0 <= float(score) <= 1):
        raise SchemaValidationError("similarity.relevance_score must be a number in [0,1]")


def validate_agent_decision(payload: dict[str, Any]) -> None:
    require_keys(
        payload,
        ["estimated_market_value", "confidence", "needs_review", "explanation", "assumptions", "comps_used"],
        "valuation_decision",
    )
