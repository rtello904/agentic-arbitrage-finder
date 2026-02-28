from __future__ import annotations

from datetime import datetime, timezone

from arbitrage_agent.config import Settings
from arbitrage_agent.models import RankedOpportunity


def _freshness_score(posted_at: datetime) -> float:
    if posted_at.tzinfo is None:
        posted_at = posted_at.replace(tzinfo=timezone.utc)
    hours_old = max(0.0, (datetime.now(timezone.utc) - posted_at).total_seconds() / 3600.0)
    return max(0.0, min(1.0, 1 - (hours_old / 72)))


def _liquidity_proxy(category: str) -> float:
    if category == "electronics":
        return 0.85
    if category == "furniture":
        return 0.7
    return 0.6


def rank_opportunities(settings: Settings, opportunities: list[RankedOpportunity]) -> list[RankedOpportunity]:
    w = settings.ranking_weights
    for op in opportunities:
        margin_norm = min(1.0, max(0.0, op.score.expected_gross_margin / 500.0))
        conf_norm = min(1.0, max(0.0, op.score.confidence))
        liq_norm = _liquidity_proxy(op.listing.category)
        fresh_norm = _freshness_score(op.listing.posted_at)
        uncertainty_penalty = 1.0 - conf_norm

        op.score.final_score = round(
            (w.margin * margin_norm)
            + (w.confidence * conf_norm)
            + (w.liquidity * liq_norm)
            + (w.freshness * fresh_norm)
            - (w.uncertainty_penalty * uncertainty_penalty),
            4,
        )

    return sorted(opportunities, key=lambda x: x.score.final_score, reverse=True)
