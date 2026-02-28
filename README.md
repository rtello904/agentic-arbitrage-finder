# Agentic Arbitrage Finder (V1)

Identifies potentially underpriced listings from the eBay Finding API, scores flip opportunities, and sends a daily email digest.

## Features
- API-first ingestion (eBay Finding API)
- Normalization + deduplication
- Agentic valuation flow (planner/researcher/critic + deterministic decision)
- Conservative thresholding (`>=30%` discount and `>= $100` expected gross margin)
- Ranking with confidence/freshness/liquidity weighting
- Daily email digest with top picks + watchlist
- SQLite persistence for runs, listings, valuations, and notifications

## Project layout
- `arbitrage_agent/`
- `config/settings.yaml`
- `data/`
- `tests/`
- `ARCHITECTURE.md`

## Setup
```bash
uv sync
cp .env.example .env
```

Set required env vars in `.env`.
- `EBAY_APP_ID=<your_ebay_app_id>`
- `EBAY_COUNTRY=US`

## Run
```bash
uv run --env-file .env python -m arbitrage_agent.cli scan --dry-run
uv run --env-file .env python -m arbitrage_agent.cli digest --date 2026-02-28
uv run --env-file .env python -m arbitrage_agent.jobs.daily_run
```

## Cron (daily at 7:00 PM local)
```cron
0 19 * * * cd /ABS/PATH/TO/PROJECT && /ABS/PATH/TO/PROJECT/.venv/bin/python -m arbitrage_agent.jobs.daily_run >> logs/daily_run.log 2>&1
```

## Notes
- V1 intentionally uses compliant API-based sources.
- Cost model is eBay-specific: acquisition shipping + resale shipping + eBay fee + payment fee + misc buffer.
- Facebook Marketplace scraping is out of scope by default.
- Gross margin estimate excludes taxes.
- If `OPENAI_API_KEY` is unset, comp relevance scoring falls back to heuristics.

## Testing
```bash
uv run --env-file .env python -m unittest discover -s tests -p 'test_*.py'
```
