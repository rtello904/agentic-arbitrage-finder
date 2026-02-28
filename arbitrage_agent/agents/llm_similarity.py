from __future__ import annotations

import json
from typing import Any

from arbitrage_agent.utils.schema import SchemaValidationError, validate_similarity_payload


class LLMSimilarityAgent:
    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    def score(self, listing_title: str, comp_title: str) -> dict[str, Any]:
        if not self.api_key:
            payload = {
                "relevance_score": self._heuristic_score(listing_title, comp_title),
                "rationale": "Heuristic fallback due to missing OPENAI_API_KEY",
                "condition_adjustment": 0.0,
            }
            validate_similarity_payload(payload)
            return payload

        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.api_key)
            response = client.responses.create(
                model="gpt-4.1-mini",
                input=[
                    {
                        "role": "system",
                        "content": (
                            "Return strict JSON with keys: relevance_score (0-1 float), "
                            "rationale (string), condition_adjustment (float)."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Listing: {listing_title}\nComparable: {comp_title}",
                    },
                ],
                temperature=0,
            )
            text = response.output_text
            payload = json.loads(text)
            validate_similarity_payload(payload)
            return payload
        except (ImportError, json.JSONDecodeError, SchemaValidationError, Exception):
            payload = {
                "relevance_score": self._heuristic_score(listing_title, comp_title),
                "rationale": "Fallback heuristic after LLM scoring failure",
                "condition_adjustment": 0.0,
            }
            validate_similarity_payload(payload)
            return payload

    @staticmethod
    def _heuristic_score(a: str, b: str) -> float:
        a_tokens = set(a.lower().split())
        b_tokens = set(b.lower().split())
        if not a_tokens or not b_tokens:
            return 0.3
        overlap = len(a_tokens.intersection(b_tokens)) / max(1, len(a_tokens.union(b_tokens)))
        return round(0.35 + (0.65 * overlap), 3)
