# Arbitrage Agent Architecture (High Level)

## 1) Purpose
This system scans eBay listings, estimates fair market value, identifies likely arbitrage opportunities (buy low, resell higher), and sends a daily email digest with top candidates.

## 2) Core Flow
```mermaid
flowchart LR
    A[eBay Finding API] --> B[Ingestion Adapter]
    B --> C[Normalization + Deduplication]
    C --> D[Valuation Agent]
    D --> E[Arbitrage Scoring]
    E --> F[Ranking]
    F --> G[Email Digest]
    C --> H[(SQLite)]
    D --> H
    E --> H
    G --> H
```

## 3) Runtime Pipeline
```mermaid
sequenceDiagram
    participant Job as Daily Job / CLI
    participant Adapter as EbayFindingAdapter
    participant Norm as Normalization
    participant Val as ValuationAgent
    participant Score as Scoring + Ranking
    participant DB as SQLite
    participant Mail as EmailNotifier

    Job->>Adapter: fetch(search queries, since_ts)
    Adapter-->>Job: RawListing[]
    Job->>DB: save raw listings
    Job->>Norm: normalize + dedupe
    Norm-->>Job: Listing[]
    loop each listing
        Job->>Val: valuate(listing)
        Val-->>Job: ValuationResult
        Job->>Score: score_opportunity
        Score-->>Job: OpportunityScore
        Job->>DB: save listing + valuation + opportunity
    end
    Job->>Score: rank opportunities
    Score-->>Job: top picks + watchlist
    Job->>Mail: render + send digest
    Job->>DB: save notification + run stats
```

## 4) Main Components
- **Ingestion**: `arbitrage_agent/adapters/ebay_finding.py`
  - Calls eBay Finding API using `EBAY_APP_ID`.
  - Returns canonical `RawListing` objects.

- **Normalization/Deduplication**: `arbitrage_agent/normalization.py`
  - Normalizes title/fields.
  - Generates dedupe key to avoid repeated opportunities.

- **Valuation Agent**: `arbitrage_agent/agents/valuator.py`
  - Uses comps provider + optional LLM similarity scoring.
  - Produces estimated market value + confidence + explanation.

- **Scoring Engine**: `arbitrage_agent/scoring.py`
  - Computes discount and expected gross margin.
  - Uses eBay-specific costs:
    - acquisition shipping
    - resale shipping
    - marketplace fee percentage
    - payment fee percentage
    - misc buffer

- **Ranking**: `arbitrage_agent/ranking.py`
  - Ranks by weighted margin/confidence/liquidity/freshness with uncertainty penalty.

- **Notifications**: `arbitrage_agent/notifications/emailer.py`
  - Builds digest email with top picks and watchlist.

- **Persistence**: `arbitrage_agent/persistence/db.py`
  - SQLite tables for raw listings, normalized listings, valuations, opportunities, runs, notifications.

## 5) Configuration Model
- Static config: `config/settings.yaml`
- Secrets/runtime overrides: `.env`
- Important runtime env vars:
  - `EBAY_APP_ID`
  - `EBAY_COUNTRY`
  - `EMAIL_*` and `SMTP_*` settings
  - optional `OPENAI_API_KEY`

## 6) Decision Logic (Simplified)
A listing is a strong candidate only if it passes all of:
- Discount threshold (`deal_min_discount`, default 30%)
- Expected gross margin threshold (`deal_min_margin`, default $100)
- Valuation confidence threshold

Items that fail thresholds but still look interesting are placed in **watchlist**.

## 7) Data Model Snapshot
```mermaid
erDiagram
    RAW_LISTINGS ||--o{ LISTINGS_NORMALIZED : becomes
    LISTINGS_NORMALIZED ||--o{ VALUATIONS : has
    LISTINGS_NORMALIZED ||--o{ OPPORTUNITIES : has
    RUNS ||--o{ NOTIFICATIONS : may_trigger

    RAW_LISTINGS {
        int id
        string source_id
        string payload
        datetime created_at
    }
    LISTINGS_NORMALIZED {
        int id
        string source_id
        string dedupe_key
        string title
        float price
        string payload
    }
    VALUATIONS {
        int id
        string listing_source_id
        float estimated_market_value
        float confidence
        string payload
    }
    OPPORTUNITIES {
        int id
        string listing_source_id
        float discount_pct
        float expected_gross_margin
        float final_score
        string payload
    }
    RUNS {
        int id
        string run_type
        string status
        string stats
    }
    NOTIFICATIONS {
        int id
        string recipient
        string subject
        string payload
    }
```

## 8) Operational Modes
- **Scan only** (no email):
  - `uv run --env-file .env python -m arbitrage_agent.cli scan --dry-run`
- **Scan + digest**:
  - `uv run --env-file .env python -m arbitrage_agent.cli digest --date YYYY-MM-DD`
- **Daily scheduled run**:
  - `uv run --env-file .env python -m arbitrage_agent.jobs.daily_run`

## 9) Extension Points
- Replace heuristic comps provider with a production sold-comps API.
- Add richer category-specific valuation features.
- Add second alert channel (Slack/Telegram/SMS).
- Add human feedback loop to improve ranking over time.
