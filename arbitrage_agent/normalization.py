from __future__ import annotations

import hashlib
import re

from arbitrage_agent.models import Listing, RawListing


def normalize_title(title: str) -> str:
    title = title.lower().strip()
    title = re.sub(r"[^a-z0-9\s]", "", title)
    title = re.sub(r"\s+", " ", title)
    return title


def price_band(price: float, bucket: int = 25) -> int:
    if price <= 0:
        return 0
    return int(price // bucket)


def dedupe_key_for_listing(raw: RawListing) -> str:
    title_part = normalize_title(raw.title)
    geo_part = raw.location.lower().strip()
    band = price_band(raw.price)
    image_seed = raw.images[0] if raw.images else raw.url
    digest = hashlib.sha256(image_seed.encode("utf-8")).hexdigest()[:10]
    return f"{title_part}|{band}|{geo_part}|{digest}"


def normalize_listing(raw: RawListing) -> Listing:
    return Listing(
        source_name=raw.source_name,
        source_id=raw.source_id,
        title=raw.title.strip(),
        description=raw.description.strip(),
        price=float(raw.price),
        currency=raw.currency or "USD",
        location=raw.location.strip(),
        posted_at=raw.posted_at,
        url=raw.url,
        images=raw.images,
        seller_meta=raw.seller_meta,
        category=raw.category,
        dedupe_key=dedupe_key_for_listing(raw),
    )


def dedupe_listings(listings: list[Listing]) -> list[Listing]:
    seen: set[str] = set()
    deduped: list[Listing] = []
    for listing in listings:
        if listing.dedupe_key in seen:
            continue
        seen.add(listing.dedupe_key)
        deduped.append(listing)
    return deduped
