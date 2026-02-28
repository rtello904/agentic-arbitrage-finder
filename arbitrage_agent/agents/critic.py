from __future__ import annotations


def assess_confidence(comps: list[dict], similarity_scores: list[float]) -> float:
    if not comps:
        return 0.0
    avg_similarity = sum(similarity_scores) / len(similarity_scores) if similarity_scores else 0.45
    comp_count_bonus = min(len(comps) / 5.0, 1.0) * 0.25
    confidence = max(0.0, min(1.0, (avg_similarity * 0.75) + comp_count_bonus))
    return round(confidence, 3)


def needs_review(confidence: float, threshold: float) -> bool:
    return confidence < threshold
