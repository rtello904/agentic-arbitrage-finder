from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from arbitrage_agent.adapters.base import ListingSourceAdapter
from arbitrage_agent.models import RawListing
from arbitrage_agent.utils.logging import get_logger

LOGGER = get_logger(__name__)


class EbayFindingAdapter(ListingSourceAdapter):
    source_name = "ebay"

    def __init__(self, app_id: str, country: str = "US") -> None:
        self.app_id = app_id
        self.country = country

    def fetch(self, search_config: dict[str, str], since_ts: datetime | None) -> list[RawListing]:
        if not self.app_id:
            raise RuntimeError("EBAY_APP_ID is required")

        listings: list[RawListing] = []
        for category, query in search_config.items():
            terms = [t.strip() for t in query.split("|") if t.strip()] or [query]
            for term in terms:
                payload = self._request(term)
                search_result = (
                    payload.get("findItemsByKeywordsResponse", [{}])[0]
                    .get("searchResult", [{}])[0]
                    .get("item", [])
                )
                for item in search_result:
                    listing = self._item_to_listing(item, category)
                    if since_ts and listing.posted_at < since_ts:
                        continue
                    listings.append(listing)

        return listings

    def _request(self, keyword: str) -> dict[str, Any]:
        params = {
            "OPERATION-NAME": "findItemsByKeywords",
            "SERVICE-VERSION": "1.13.0",
            "SECURITY-APPNAME": self.app_id,
            "RESPONSE-DATA-FORMAT": "JSON",
            "REST-PAYLOAD": "true",
            "keywords": keyword,
            "paginationInput.entriesPerPage": "30",
            "itemFilter(0).name": "LocatedIn",
            "itemFilter(0).value": self.country,
            "itemFilter(1).name": "HideDuplicateItems",
            "itemFilter(1).value": "true",
            "itemFilter(2).name": "ListingType",
            "itemFilter(2).value(0)": "AuctionWithBIN",
            "itemFilter(2).value(1)": "FixedPrice",
            "outputSelector(0)": "SellerInfo",
            "outputSelector(1)": "PictureURLLarge",
        }
        url = f"https://svcs.ebay.com/services/search/FindingService/v1?{urlencode(params)}"

        req_headers = {
            "User-Agent": "ArbitrageAgent/1.0",
            "Accept": "application/json",
        }

        request = Request(url, headers=req_headers)
        with urlopen(request, timeout=30) as response:  # noqa: S310
            raw = response.read().decode("utf-8", errors="replace")
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            LOGGER.warning("Failed to parse eBay response for keyword=%s", keyword)
            return {}

    def _item_to_listing(self, item: dict[str, Any], category: str) -> RawListing:
        item_id = _first(item.get("itemId"))
        title = _first(item.get("title"))
        view_url = _first(item.get("viewItemURL"))
        location = _first(item.get("location"))

        start_time = _first(item.get("listingInfo", [{}])[0].get("startTime"))
        posted_at = _parse_ebay_time(start_time)

        price_data = item.get("sellingStatus", [{}])[0].get("currentPrice", [{}])[0]
        price = float(price_data.get("__value__", 0) or 0)
        currency = str(price_data.get("@currencyId", "USD"))
        shipping_data = item.get("shippingInfo", [{}])[0].get("shippingServiceCost", [{}])[0]
        shipping_cost = _parse_float(shipping_data.get("__value__"))

        images: list[str] = []
        img = _first(item.get("pictureURLLarge")) or _first(item.get("galleryURL"))
        if img:
            images.append(str(img))

        seller = item.get("sellerInfo", [{}])[0]

        return RawListing(
            source_name=self.source_name,
            source_id=str(item_id),
            title=str(title),
            description=str(title),
            price=price,
            currency=currency,
            location=str(location),
            posted_at=posted_at,
            url=str(view_url),
            images=images,
            seller_meta={
                "seller_username": _first(seller.get("sellerUserName")),
                "feedback_score": _first(seller.get("feedbackScore")),
                "shipping_cost": shipping_cost,
            },
            category=category,
        )


def _first(value: Any) -> Any:
    if isinstance(value, list):
        return value[0] if value else ""
    return value


def _parse_ebay_time(value: str) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(timezone.utc)


def _parse_float(value: Any) -> float | None:
    try:
        if value in ("", None):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None
