from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import quote_plus

from arbitrage_agent.adapters.base import ListingSourceAdapter
from arbitrage_agent.models import RawListing
from arbitrage_agent.utils.logging import get_logger

LOGGER = get_logger(__name__)

CATEGORY_MAP = {
    "electronics": "ela",
    "furniture": "fua",
}


class CraigslistRssAdapter(ListingSourceAdapter):
    source_name = "craigslist"

    def __init__(self, city_slug: str = "jacksonville") -> None:
        self.city_slug = city_slug

    def _rss_url(self, category: str, query: str) -> str:
        section = CATEGORY_MAP.get(category, "sss")
        encoded_query = quote_plus(query, safe="")
        return f"https://{self.city_slug}.craigslist.org/search/{section}?format=rss&query={encoded_query}"

    def fetch(self, search_config: dict[str, str], since_ts: datetime | None) -> list[RawListing]:
        try:
            import feedparser  # type: ignore
        except ImportError as exc:
            raise RuntimeError("feedparser is required for Craigslist RSS ingestion") from exc
        listings: list[RawListing] = []
        for category, query in search_config.items():
            # Craigslist RSS can return malformed XML for OR-style queries.
            # Fan out into one term per feed request and merge results.
            terms = [t.strip() for t in query.split("|") if t.strip()] or [query]
            for term in terms:
                url = self._rss_url(category, term)
                feed = feedparser.parse(
                    url,
                    agent="Mozilla/5.0 (compatible; ArbitrageAgent/1.0; +https://example.local)",
                    request_headers={"Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.8"},
                )
                if getattr(feed, "bozo", 0) and not getattr(feed, "entries", []):
                    LOGGER.warning(
                        "Failed parsing RSS feed with no entries: %s (%s)",
                        url,
                        getattr(feed, "bozo_exception", "unknown parser error"),
                    )
                    continue
                if getattr(feed, "bozo", 0):
                    LOGGER.warning(
                        "RSS feed parsed with warnings; continuing: %s (%s)",
                        url,
                        getattr(feed, "bozo_exception", "unknown parser warning"),
                    )
                for entry in feed.entries:
                    listing = self._entry_to_listing(entry, category)
                    if since_ts and listing.posted_at < since_ts:
                        continue
                    listings.append(listing)
        return listings

    def _entry_to_listing(self, entry: Any, category: str) -> RawListing:
        raw_price = 0.0
        tags = getattr(entry, "tags", [])
        for tag in tags:
            if getattr(tag, "term", "").startswith("$"):
                try:
                    raw_price = float(str(tag.term).replace("$", "").replace(",", ""))
                except ValueError:
                    pass

        published = getattr(entry, "published", None)
        posted_at = parsedate_to_datetime(published) if published else datetime.now(timezone.utc)

        return RawListing(
            source_name=self.source_name,
            source_id=str(getattr(entry, "id", getattr(entry, "link", ""))),
            title=str(getattr(entry, "title", "")).strip(),
            description=str(getattr(entry, "summary", "")).strip(),
            price=raw_price,
            currency="USD",
            location=str(getattr(entry, "where", "Jacksonville, FL")),
            posted_at=posted_at,
            url=str(getattr(entry, "link", "")),
            images=[],
            seller_meta={},
            category=category,
        )
