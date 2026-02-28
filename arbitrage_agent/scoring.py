from __future__ import annotations

from arbitrage_agent.config import Settings
from arbitrage_agent.models import Listing, OpportunityScore, ValuationResult


def compute_discount_pct(ask_price: float, market_value: float) -> float:
    if market_value <= 0:
        return 0.0
    return (market_value - ask_price) / market_value


def _shipping_cost_from_listing(listing: Listing, default_value: float) -> float:
    raw = listing.seller_meta.get("shipping_cost")
    try:
        if raw in (None, ""):
            return default_value
        return max(0.0, float(raw))
    except (TypeError, ValueError):
        return default_value


def estimate_costs(settings: Settings, listing: Listing, market_value: float) -> float:
    acquisition_shipping = _shipping_cost_from_listing(
        listing,
        settings.cost_assumptions.acquisition_shipping_default,
    )
    resale_shipping = settings.cost_assumptions.resale_shipping_cost
    resale_fee = market_value * settings.cost_assumptions.resale_fee_pct
    payment_fee = market_value * settings.cost_assumptions.payment_fee_pct
    misc = settings.cost_assumptions.misc_buffer
    return acquisition_shipping + resale_shipping + resale_fee + payment_fee + misc


def score_opportunity(settings: Settings, listing: Listing, valuation: ValuationResult) -> OpportunityScore:
    discount = compute_discount_pct(listing.price, valuation.estimated_market_value)
    costs = estimate_costs(settings, listing, valuation.estimated_market_value)
    gross_margin = valuation.estimated_market_value - listing.price - costs

    reasons: list[str] = []
    risk_flags: list[str] = []

    if discount >= settings.deal_min_discount:
        reasons.append(f"Discount {discount:.1%} meets threshold")
    else:
        risk_flags.append(f"Discount {discount:.1%} below threshold")

    if gross_margin >= settings.deal_min_margin:
        reasons.append(f"Gross margin ${gross_margin:.2f} meets threshold")
    else:
        risk_flags.append(f"Gross margin ${gross_margin:.2f} below threshold")

    if valuation.needs_review:
        risk_flags.append("Low valuation confidence")
    if "shipping_cost" not in listing.seller_meta:
        risk_flags.append("Acquisition shipping unavailable; using default")

    passed = (
        discount >= settings.deal_min_discount
        and gross_margin >= settings.deal_min_margin
        and not valuation.needs_review
    )

    return OpportunityScore(
        listing_source_id=listing.source_id,
        discount_pct=round(discount, 4),
        expected_gross_margin=round(gross_margin, 2),
        estimated_costs=round(costs, 2),
        confidence=valuation.confidence,
        passed_thresholds=passed,
        reasons=reasons,
        risk_flags=risk_flags,
        final_score=0.0,
    )
