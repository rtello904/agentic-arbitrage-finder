from __future__ import annotations

from datetime import datetime, timedelta, timezone

from arbitrage_agent.adapters.ebay_finding import EbayFindingAdapter
from arbitrage_agent.agents.planner import build_search_queries
from arbitrage_agent.agents.researcher import HeuristicCompsProvider
from arbitrage_agent.agents.valuator import ValuationAgent
from arbitrage_agent.config import Settings
from arbitrage_agent.models import RankedOpportunity
from arbitrage_agent.normalization import dedupe_listings, normalize_listing
from arbitrage_agent.notifications.emailer import DigestRenderer, EmailNotifier
from arbitrage_agent.persistence.db import Database
from arbitrage_agent.ranking import rank_opportunities
from arbitrage_agent.scoring import score_opportunity
from arbitrage_agent.utils.logging import get_logger

LOGGER = get_logger(__name__)


class ArbitragePipeline:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.adapter = EbayFindingAdapter(
            app_id=self.settings.ebay_app_id,
            country=self.settings.ebay_country,
        )
        self.db = Database(settings.database_path)
        self.db.init_schema()
        self.valuator = ValuationAgent(settings=settings, comps_provider=HeuristicCompsProvider())

    def scan(self) -> tuple[list[RankedOpportunity], list[RankedOpportunity]]:
        search_cfg = build_search_queries(self.settings)
        since = datetime.now(timezone.utc) - timedelta(days=1)

        raw_listings = self.adapter.fetch(search_cfg, since)
        for raw in raw_listings:
            self.db.save_raw_listing(raw)

        normalized = [normalize_listing(x) for x in raw_listings]
        deduped = dedupe_listings(normalized)

        ranked: list[RankedOpportunity] = []
        for listing in deduped:
            if self.db.was_notified(listing.source_id):
                continue

            self.db.save_listing(listing)
            valuation = self.valuator.valuate(listing)
            self.db.save_valuation(valuation)
            op = score_opportunity(self.settings, listing, valuation)

            ranked.append(RankedOpportunity(listing=listing, valuation=valuation, score=op))
            self.db.save_opportunity(op)

        ranked = rank_opportunities(self.settings, ranked)
        top_picks = [r for r in ranked if r.score.passed_thresholds][: self.settings.digest_top_n]
        watchlist = [r for r in ranked if not r.score.passed_thresholds][: self.settings.digest_top_n]

        self.db.save_run(
            run_type="scan",
            status="ok",
            stats={
                "raw_count": len(raw_listings),
                "deduped_count": len(deduped),
                "top_picks": len(top_picks),
                "watchlist": len(watchlist),
            },
        )
        return top_picks, watchlist

    def send_digest(self, top_picks: list[RankedOpportunity], watchlist: list[RankedOpportunity]) -> str:
        renderer = DigestRenderer()
        subject, body = renderer.render(self.settings, top_picks, watchlist)

        notifier = EmailNotifier(self.settings)
        notifier.send(subject, body)

        self.db.save_notification(
            channel="email",
            recipient=self.settings.email_to,
            subject=subject,
            payload={
                "top_picks": [r.listing.source_id for r in top_picks],
                "watchlist": [r.listing.source_id for r in watchlist],
            },
        )

        self.db.save_run(
            run_type="digest",
            status="ok",
            stats={"subject": subject, "top_picks": len(top_picks), "watchlist": len(watchlist)},
        )

        LOGGER.info("Sent digest email to %s", self.settings.email_to)
        return subject
