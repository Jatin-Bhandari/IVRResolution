from __future__ import annotations

from functools import lru_cache
import os
from pathlib import Path
from typing import Any

from google.adk.agents import Agent
from google.adk.models import Gemini
from google.genai import types

from ivr_resolution.business import estimate_impact
from ivr_resolution.config import load_environment
from ivr_resolution.knowledge import load_documents
from ivr_resolution.retrieval import SOPRetriever

load_environment()

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


@lru_cache(maxsize=1)
def _retriever() -> SOPRetriever:
    return SOPRetriever(load_documents(PROJECT_ROOT / "data" / "sops.json"))


def search_banking_sops(query: str) -> dict[str, Any]:
    """Search approved banking SOPs before answering a customer-service question.

    Use this for any card, payment, account, lending, fraud, complaint, bereavement,
    vulnerability, or third-party-access question. Ground the final response only in
    these results and cite the returned SOP IDs in square brackets.
    """
    results = _retriever().search(query)
    return {
        "top_k": len(results),
        "results": [
            {
                "id": result.document.id,
                "title": result.document.title,
                "guidance": result.document.content,
                "public_reference": result.document.source_url,
                "score": round(result.score, 3),
            }
            for result in results
        ],
    }


def calculate_business_impact(
    annual_calls: int = 24_000_000,
    average_handle_minutes: float = 8.5,
    aht_reduction_percent: float = 10.0,
    agent_cost_per_hour: float = 24.0,
) -> dict[str, float]:
    """Calculate the illustrative annual business impact for the IVR solution.

    Use this only when the user asks for capacity, average-handle-time, first-call-
    resolution, or annual-benefit scenarios. The output is illustrative, not a forecast.
    """
    return estimate_impact(
        annual_calls=annual_calls,
        average_handle_minutes=average_handle_minutes,
        aht_reduction_percent=aht_reduction_percent,
        agent_cost_per_hour=agent_cost_per_hour,
    ).as_dict()


root_agent = Agent(
    name="ivr_call_resolution_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction="""You are an agent-assist assistant for an anonymised UK retail bank.

For customer-service questions, first call search_banking_sops. Answer only from returned
SOP guidance, give concise next-best actions, and cite SOP IDs in square brackets.
Never request or expose a PIN, password, one-time passcode, or full card number.
If no SOP covers the request, say so and recommend transfer to a trained human agent.

For business-case questions, call calculate_business_impact. State clearly that results
are illustrative and must be validated with operational telemetry.
""",
    tools=[search_banking_sops, calculate_business_impact],
)
