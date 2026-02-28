from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class RawListing:
    source_name: str
    source_id: str
    title: str
    description: str
    price: float
    currency: str
    location: str
    posted_at: datetime
    url: str
    images: list[str] = field(default_factory=list)
    seller_meta: dict[str, Any] = field(default_factory=dict)
    category: str = "unknown"


@dataclass
class Listing:
    source_name: str
    source_id: str
    title: str
    description: str
    price: float
    currency: str
    location: str
    posted_at: datetime
    url: str
    images: list[str] = field(default_factory=list)
    seller_meta: dict[str, Any] = field(default_factory=dict)
    category: str = "unknown"
    dedupe_key: str = ""


@dataclass
class ValuationResult:
    listing_source_id: str
    estimated_market_value: float
    confidence: float
    comps_used: list[dict[str, Any]]
    assumptions: list[str]
    needs_review: bool
    explanation: str


@dataclass
class OpportunityScore:
    listing_source_id: str
    discount_pct: float
    expected_gross_margin: float
    estimated_costs: float
    confidence: float
    passed_thresholds: bool
    reasons: list[str]
    risk_flags: list[str]
    final_score: float


@dataclass
class RankedOpportunity:
    listing: Listing
    valuation: ValuationResult
    score: OpportunityScore
