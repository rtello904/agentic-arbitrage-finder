from __future__ import annotations

import re
from abc import ABC, abstractmethod

from arbitrage_agent.models import Listing


class CompsProvider(ABC):
    @abstractmethod
    def get_comps(self, listing: Listing) -> list[dict[str, float | str]]:
        raise NotImplementedError


class HeuristicCompsProvider(CompsProvider):
    """Fallback comps provider for v1 that uses lightweight title heuristics.

    In production, replace with an API-backed sold-listings provider.
    """

    def get_comps(self, listing: Listing) -> list[dict[str, float | str]]:
        title = listing.title.lower()
        base_multiplier = 1.0

        if re.search(r"iphone|macbook|laptop|ps5|xbox|oled|tv", title):
            base_multiplier = 1.55
        elif re.search(r"sofa|couch|dresser|table|desk|chair", title):
            base_multiplier = 1.4
        elif re.search(r"monitor|camera|tablet", title):
            base_multiplier = 1.45
        else:
            base_multiplier = 1.25

        market = max(listing.price * base_multiplier, listing.price + 60)
        return [
            {"title": f"Comparable A for {listing.title[:40]}", "sold_price": round(market * 0.95, 2)},
            {"title": f"Comparable B for {listing.title[:40]}", "sold_price": round(market, 2)},
            {"title": f"Comparable C for {listing.title[:40]}", "sold_price": round(market * 1.05, 2)},
        ]
