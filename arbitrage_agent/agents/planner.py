from __future__ import annotations

from arbitrage_agent.config import Settings


def build_search_queries(settings: Settings) -> dict[str, str]:
    queries: dict[str, str] = {}
    for category in settings.categories:
        terms = settings.search_terms.get(category, [])
        if not terms:
            terms = ["sale"]
        queries[category] = "|".join(terms[:6])
    return queries
