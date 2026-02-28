from datetime import datetime, timezone
from unittest import TestCase

from arbitrage_agent.config import CostAssumptions, RankingWeights, Settings
from arbitrage_agent.models import Listing, OpportunityScore, RankedOpportunity, ValuationResult
from arbitrage_agent.notifications.emailer import DigestRenderer


class EmailRenderTests(TestCase):
    def test_render_contains_listing(self) -> None:
        settings = Settings(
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

        listing = Listing(
            source_name="ebay",
            source_id="1",
            title="PS5 bundle",
            description="",
            price=300,
            currency="USD",
            location="JAX",
            posted_at=datetime.now(timezone.utc),
            url="http://item",
            category="electronics",
            dedupe_key="k",
        )
        valuation = ValuationResult("1", 500, 0.88, [], [], False, "good")
        score = OpportunityScore("1", 0.4, 120, 80, 0.88, True, ["Good discount"], [], 0.9)
        op = RankedOpportunity(listing, valuation, score)

        subject, body = DigestRenderer().render(settings, [op], [])
        self.assertIn("PS5 bundle", body)
        self.assertIn("Arbitrage Digest", subject)
