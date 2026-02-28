from __future__ import annotations

from statistics import mean

from arbitrage_agent.agents.critic import assess_confidence, needs_review
from arbitrage_agent.agents.llm_similarity import LLMSimilarityAgent
from arbitrage_agent.agents.researcher import CompsProvider
from arbitrage_agent.config import Settings
from arbitrage_agent.models import Listing, ValuationResult
from arbitrage_agent.utils.schema import validate_agent_decision


class ValuationAgent:
    def __init__(self, settings: Settings, comps_provider: CompsProvider) -> None:
        self.settings = settings
        self.comps_provider = comps_provider
        self.similarity_agent = LLMSimilarityAgent(settings.openai_api_key)

    def valuate(self, listing: Listing) -> ValuationResult:
        comps = self.comps_provider.get_comps(listing)
        sold_prices: list[float] = []
        similarity_scores: list[float] = []
        similarity_notes: list[str] = []

        for comp in comps:
            sold_prices.append(float(comp.get("sold_price", 0)))
            scored = self.similarity_agent.score(listing.title, str(comp.get("title", "")))
            similarity_scores.append(float(scored["relevance_score"]))
            similarity_notes.append(str(scored["rationale"]))

        estimated = mean(sold_prices) if sold_prices else listing.price
        confidence = assess_confidence(comps, similarity_scores)
        review = needs_review(confidence, self.settings.confidence_threshold)

        decision_payload = {
            "estimated_market_value": round(estimated, 2),
            "confidence": confidence,
            "needs_review": review,
            "explanation": (
                f"Estimated value from {len(comps)} comps with avg similarity "
                f"{(sum(similarity_scores)/len(similarity_scores)) if similarity_scores else 0:.2f}"
            ),
            "assumptions": [
                "Comps are condition-adjusted by heuristic/LLM relevance scoring",
                "Gross margin ignores taxes",
            ] + similarity_notes[:2],
            "comps_used": comps,
        }
        validate_agent_decision(decision_payload)

        return ValuationResult(
            listing_source_id=listing.source_id,
            estimated_market_value=float(decision_payload["estimated_market_value"]),
            confidence=float(decision_payload["confidence"]),
            comps_used=comps,
            assumptions=list(decision_payload["assumptions"]),
            needs_review=bool(decision_payload["needs_review"]),
            explanation=str(decision_payload["explanation"]),
        )
