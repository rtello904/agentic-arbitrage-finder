from datetime import datetime, timezone
from unittest import TestCase

from arbitrage_agent.models import RawListing
from arbitrage_agent.normalization import dedupe_key_for_listing, dedupe_listings, normalize_listing, normalize_title, price_band


class NormalizationTests(TestCase):
    def test_normalize_title(self) -> None:
        self.assertEqual(normalize_title("  PS5!!! Bundle "), "ps5 bundle")

    def test_price_band(self) -> None:
        self.assertEqual(price_band(99, bucket=25), 3)

    def test_dedupe_logic(self) -> None:
        raw = RawListing(
            source_name="ebay",
            source_id="1",
            title="Iphone 13",
            description="great",
            price=300,
            currency="USD",
            location="Jacksonville",
            posted_at=datetime.now(timezone.utc),
            url="http://x",
            category="electronics",
        )
        listing1 = normalize_listing(raw)
        raw.source_id = "2"
        listing2 = normalize_listing(raw)

        self.assertEqual(dedupe_key_for_listing(raw), listing2.dedupe_key)
        deduped = dedupe_listings([listing1, listing2])
        self.assertEqual(len(deduped), 1)
