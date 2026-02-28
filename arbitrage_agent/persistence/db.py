from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from arbitrage_agent.models import Listing, OpportunityScore, RawListing, ValuationResult


class Database:
    def __init__(self, path: str) -> None:
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row

    def init_schema(self) -> None:
        cur = self.conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS listings_raw (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_name TEXT,
                source_id TEXT,
                payload TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS listings_normalized (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id TEXT UNIQUE,
                dedupe_key TEXT,
                category TEXT,
                title TEXT,
                price REAL,
                location TEXT,
                posted_at TEXT,
                url TEXT,
                payload TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS valuations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                listing_source_id TEXT,
                estimated_market_value REAL,
                confidence REAL,
                needs_review INTEGER,
                explanation TEXT,
                payload TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS opportunities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                listing_source_id TEXT,
                discount_pct REAL,
                expected_gross_margin REAL,
                estimated_costs REAL,
                confidence REAL,
                passed_thresholds INTEGER,
                final_score REAL,
                payload TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_type TEXT,
                status TEXT,
                stats TEXT,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel TEXT,
                recipient TEXT,
                subject TEXT,
                payload TEXT,
                sent_at TEXT
            );
            """
        )
        self.conn.commit()

    def save_raw_listing(self, raw: RawListing) -> None:
        self.conn.execute(
            "INSERT INTO listings_raw (source_name, source_id, payload, created_at) VALUES (?, ?, ?, ?)",
            (
                raw.source_name,
                raw.source_id,
                json.dumps(_safe_dataclass(raw)),
                _now(),
            ),
        )
        self.conn.commit()

    def save_listing(self, listing: Listing) -> None:
        self.conn.execute(
            """
            INSERT OR IGNORE INTO listings_normalized
            (source_id, dedupe_key, category, title, price, location, posted_at, url, payload, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                listing.source_id,
                listing.dedupe_key,
                listing.category,
                listing.title,
                listing.price,
                listing.location,
                listing.posted_at.isoformat(),
                listing.url,
                json.dumps(_safe_dataclass(listing)),
                _now(),
            ),
        )
        self.conn.commit()

    def was_notified(self, source_id: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM notifications WHERE payload LIKE ? LIMIT 1",
            (f'%"listing_source_id": "{source_id}"%',),
        ).fetchone()
        return bool(row)

    def save_valuation(self, valuation: ValuationResult) -> None:
        self.conn.execute(
            """
            INSERT INTO valuations
            (listing_source_id, estimated_market_value, confidence, needs_review, explanation, payload, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                valuation.listing_source_id,
                valuation.estimated_market_value,
                valuation.confidence,
                1 if valuation.needs_review else 0,
                valuation.explanation,
                json.dumps(_safe_dataclass(valuation)),
                _now(),
            ),
        )
        self.conn.commit()

    def save_opportunity(self, op: OpportunityScore) -> None:
        self.conn.execute(
            """
            INSERT INTO opportunities
            (listing_source_id, discount_pct, expected_gross_margin, estimated_costs, confidence,
             passed_thresholds, final_score, payload, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                op.listing_source_id,
                op.discount_pct,
                op.expected_gross_margin,
                op.estimated_costs,
                op.confidence,
                1 if op.passed_thresholds else 0,
                op.final_score,
                json.dumps(_safe_dataclass(op)),
                _now(),
            ),
        )
        self.conn.commit()

    def save_run(self, run_type: str, status: str, stats: dict) -> None:
        self.conn.execute(
            "INSERT INTO runs (run_type, status, stats, created_at) VALUES (?, ?, ?, ?)",
            (run_type, status, json.dumps(stats), _now()),
        )
        self.conn.commit()

    def save_notification(self, channel: str, recipient: str, subject: str, payload: dict) -> None:
        self.conn.execute(
            "INSERT INTO notifications (channel, recipient, subject, payload, sent_at) VALUES (?, ?, ?, ?, ?)",
            (channel, recipient, subject, json.dumps(payload), _now()),
        )
        self.conn.commit()


def _safe_dataclass(obj: object) -> dict:
    data = asdict(obj)
    for k, v in list(data.items()):
        if isinstance(v, datetime):
            data[k] = v.isoformat()
    return data


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
