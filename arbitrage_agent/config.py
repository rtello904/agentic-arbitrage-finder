from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class CostAssumptions:
    acquisition_shipping_default: float
    resale_shipping_cost: float
    resale_fee_pct: float
    payment_fee_pct: float
    misc_buffer: float


@dataclass
class RankingWeights:
    margin: float
    confidence: float
    liquidity: float
    freshness: float
    uncertainty_penalty: float


@dataclass
class Settings:
    city: str
    categories: list[str]
    search_terms: dict[str, list[str]]
    cost_assumptions: CostAssumptions
    ranking_weights: RankingWeights
    digest_top_n: int
    confidence_threshold: float
    schedule_time_local: str
    deal_min_discount: float
    deal_min_margin: float
    database_path: str
    email_provider: str
    email_from: str
    email_to: str
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_pass: str
    ebay_app_id: str
    ebay_country: str
    openai_api_key: str


def _load_yaml(path: Path) -> dict[str, Any]:
    try:
        import yaml  # type: ignore
    except ImportError:
        return {}
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default)


def load_settings(config_path: str = "config/settings.yaml") -> Settings:
    raw = _load_yaml(Path(config_path))

    city = _env("CITY", raw.get("city", "Jacksonville,FL"))
    categories = [
        c.strip()
        for c in _env("CATEGORIES", ",".join(raw.get("categories", ["electronics", "furniture"]))).split(",")
        if c.strip()
    ]

    cost_raw = raw.get("cost_assumptions", {})
    ranking_raw = raw.get("ranking_weights", {})

    return Settings(
        city=city,
        categories=categories,
        search_terms=raw.get("search_terms", {}),
        cost_assumptions=CostAssumptions(
            acquisition_shipping_default=float(cost_raw.get("acquisition_shipping_default", 15.0)),
            resale_shipping_cost=float(cost_raw.get("resale_shipping_cost", 18.0)),
            resale_fee_pct=float(cost_raw.get("resale_fee_pct", 0.12)),
            payment_fee_pct=float(cost_raw.get("payment_fee_pct", 0.03)),
            misc_buffer=float(cost_raw.get("misc_buffer", 10.0)),
        ),
        ranking_weights=RankingWeights(
            margin=float(ranking_raw.get("margin", 0.35)),
            confidence=float(ranking_raw.get("confidence", 0.25)),
            liquidity=float(ranking_raw.get("liquidity", 0.2)),
            freshness=float(ranking_raw.get("freshness", 0.2)),
            uncertainty_penalty=float(ranking_raw.get("uncertainty_penalty", 0.2)),
        ),
        digest_top_n=int(raw.get("digest_top_n", 10)),
        confidence_threshold=float(raw.get("confidence_threshold", 0.6)),
        schedule_time_local=str(raw.get("schedule_time_local", "19:00")),
        deal_min_discount=float(_env("DEAL_MIN_DISCOUNT", str(raw.get("deal_min_discount", 0.30)))),
        deal_min_margin=float(_env("DEAL_MIN_MARGIN", str(raw.get("deal_min_margin", 100)))),
        database_path=_env("DATABASE_PATH", raw.get("database_path", "data/arbitrage.db")),
        email_provider=_env("EMAIL_PROVIDER", raw.get("email_provider", "smtp")),
        email_from=_env("EMAIL_FROM", raw.get("email_from", "")),
        email_to=_env("EMAIL_TO", raw.get("email_to", "")),
        smtp_host=_env("SMTP_HOST", raw.get("smtp_host", "")),
        smtp_port=int(_env("SMTP_PORT", str(raw.get("smtp_port", 587)))),
        smtp_user=_env("SMTP_USER", raw.get("smtp_user", "")),
        smtp_pass=_env("SMTP_PASS", raw.get("smtp_pass", "")),
        ebay_app_id=_env("EBAY_APP_ID", raw.get("ebay_app_id", "")),
        ebay_country=_env("EBAY_COUNTRY", raw.get("ebay_country", "US")),
        openai_api_key=_env("OPENAI_API_KEY", ""),
    )
