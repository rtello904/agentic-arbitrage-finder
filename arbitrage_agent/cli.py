from __future__ import annotations

import argparse
import sys
from datetime import datetime

from arbitrage_agent.config import load_settings
from arbitrage_agent.pipeline import ArbitragePipeline
from arbitrage_agent.utils.logging import get_logger

LOGGER = get_logger(__name__)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Arbitrage agent CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="Run listing scan")
    scan.add_argument("--dry-run", action="store_true", help="Scan without sending email")

    digest = sub.add_parser("digest", help="Run scan and send digest")
    digest.add_argument("--date", default=datetime.today().date().isoformat(), help="Digest date label")

    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    settings = load_settings()
    try:
        pipeline = ArbitragePipeline(settings)
    except Exception as exc:
        LOGGER.error("Failed to initialize pipeline: %s", exc)
        LOGGER.error("Check required credentials and env values (e.g., EBAY_APP_ID).")
        sys.exit(2)

    if args.command == "scan":
        top_picks, watchlist = pipeline.scan()
        LOGGER.info("Scan complete. top_picks=%d watchlist=%d", len(top_picks), len(watchlist))
        if not args.dry_run:
            pipeline.send_digest(top_picks, watchlist)

    elif args.command == "digest":
        top_picks, watchlist = pipeline.scan()
        subject = pipeline.send_digest(top_picks, watchlist)
        LOGGER.info("Digest sent for %s. Subject=%s", args.date, subject)


if __name__ == "__main__":
    main()
