from datetime import datetime, timezone
from unittest import TestCase

from arbitrage_agent.agents.researcher import HeuristicCompsProvider
from arbitrage_agent.agents.valuator import ValuationAgent
from arbitrage_agent.config import CostAssumptions, RankingWeights, Settings
from arbitrage_agent.models import Listing


class ValuatorTests(TestCase):
    def _settings(self) -> Settings:
        return Settings(
            city="Jacksonville,FL",
            categories=["electronics", "furniture"],
            search_terms={},
            cost_assumptions=CostAssumptions(15, 18, 0.12, 0.03, 10),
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

    def test_valuation_decision_schema(self) -> None:
        listing = Listing(
            source_name="ebay",
            source_id="1",
            title="MacBook Pro",
            description="great",
            price=400,
            currency="USD",
            location="JAX",
            posted_at=datetime.now(timezone.utc),
            url="http://item",
            category="electronics",
            dedupe_key="k",
        )
        valuation = ValuationAgent(self._settings(), HeuristicCompsProvider()).valuate(listing)
        self.assertGreater(valuation.estimated_market_value, 0)
        self.assertGreaterEqual(valuation.confidence, 0)
        self.assertLessEqual(valuation.confidence, 1)
