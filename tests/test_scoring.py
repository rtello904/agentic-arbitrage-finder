from datetime import datetime, timezone
from unittest import TestCase

from arbitrage_agent.config import CostAssumptions, RankingWeights, Settings
from arbitrage_agent.models import Listing, ValuationResult
from arbitrage_agent.scoring import compute_discount_pct, score_opportunity


class ScoringTests(TestCase):
    def _settings(self) -> Settings:
        return Settings(
            city="Jacksonville,FL",
            categories=["electronics", "furniture"],
            search_terms={},
            cost_assumptions=CostAssumptions(
                acquisition_shipping_default=15,
                resale_shipping_cost=18,
                resale_fee_pct=0.12,
                payment_fee_pct=0.03,
                misc_buffer=10,
            ),
            ranking_weights=RankingWeights(0.35, 0.25, 0.2, 0.2, 0.2),
            digest_top_n=10,
            confidence_threshold=0.6,
            schedule_time_local="19:00",
            deal_min_discount=0.3,
            deal_min_margin=100,
            database_path=":memory:",
            email_provider="smtp",
            email_from="a",
            email_to="b",
            smtp_host="h",
            smtp_port=587,
            smtp_user="u",
            smtp_pass="p",
            ebay_app_id="app",
            ebay_country="US",
            openai_api_key="",
        )

    def test_discount(self) -> None:
        self.assertAlmostEqual(compute_discount_pct(70, 100), 0.3)

    def test_threshold_pass(self) -> None:
        listing = Listing(
            source_name="ebay",
            source_id="x",
            title="ps5",
            description="",
            price=200,
            currency="USD",
            location="JAX",
            posted_at=datetime.now(timezone.utc),
            url="http://x",
            seller_meta={"shipping_cost": 12},
            category="electronics",
            dedupe_key="k",
        )
        valuation = ValuationResult(
            listing_source_id="x",
            estimated_market_value=500,
            confidence=0.9,
            comps_used=[],
            assumptions=[],
            needs_review=False,
            explanation="ok",
        )
        op = score_opportunity(self._settings(), listing, valuation)
        self.assertTrue(op.passed_thresholds)
