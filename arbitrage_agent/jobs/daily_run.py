from __future__ import annotations

from arbitrage_agent.config import load_settings
from arbitrage_agent.pipeline import ArbitragePipeline


def main() -> None:
    settings = load_settings()
    pipeline = ArbitragePipeline(settings)
    top_picks, watchlist = pipeline.scan()
    pipeline.send_digest(top_picks, watchlist)


if __name__ == "__main__":
    main()
