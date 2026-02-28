from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from arbitrage_agent.models import RawListing


class ListingSourceAdapter(ABC):
    @abstractmethod
    def fetch(self, search_config: dict[str, str], since_ts: datetime | None) -> list[RawListing]:
        raise NotImplementedError
