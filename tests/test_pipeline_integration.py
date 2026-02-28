from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import patch

from arbitrage_agent.config import CostAssumptions, RankingWeights, Settings
from arbitrage_agent.models import RawListing
from arbitrage_agent.pipeline import ArbitragePipeline


class PipelineIntegrationTests(TestCase):
    def _settings(self) -> Settings:
        return Settings(
            city="Jacksonville,FL",
            categories=["electronics", "furniture"],
            search_terms={"electronics": ["ps5"], "furniture": ["sofa"]},
            cost_assumptions=CostAssumptions(10, 15, 0.05, 0.03, 8),
            ranking_weights=RankingWeights(0.35, 0.25, 0.2, 0.2, 0.2),
            digest_top_n=10,
            confidence_threshold=0.4,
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

    @patch("arbitrage_agent.adapters.ebay_finding.EbayFindingAdapter.fetch")
    def test_end_to_end_scan(self, mock_fetch) -> None:
        mock_fetch.return_value = [
            RawListing(
                source_name="ebay",
                source_id="abc",
                title="PS5 slim",
                description="good",
                price=200,
                currency="USD",
                location="Jacksonville",
                posted_at=datetime.now(timezone.utc),
                url="http://item/abc",
                category="electronics",
            )
        ]

        pipeline = ArbitragePipeline(self._settings())
        top_picks, watchlist = pipeline.scan()

        self.assertGreaterEqual(len(top_picks) + len(watchlist), 1)
