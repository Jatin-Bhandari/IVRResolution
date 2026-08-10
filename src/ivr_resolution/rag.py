from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path

from openai import OpenAI

from .models import Document, SearchResult
from .retrieval import HybridRetriever


class IVRResolver:
    def __init__(
        self,
        documents: list[Document],
        client: OpenAI | None = None,
        model: str = "gpt-5.6-luna",
        embedding_model: str = "text-embedding-3-small",
        telemetry_path: Path | None = Path("data/telemetry.jsonl"),
    ) -> None:
        self.client = client or OpenAI()
        self.model = model
        self.telemetry_path = telemetry_path
        self.retriever = HybridRetriever(documents, self.client, embedding_model)

    def resolve(self, query: str) -> tuple[str, list[SearchResult]]:
        started = time.perf_counter()
        results = self.retriever.search(query)
        context = "\n\n".join(
            f"[{item.document.id}] {item.document.title}\n{item.document.content}"
            + (
                f"\nPublic reference: {item.document.source_url}"
                if item.document.source_url
                else ""
            )
            for item in results
        )
        response = self.client.responses.create(
            model=self.model,
            instructions=(
                "You assist a bank IVR agent. Answer only from the supplied SOP context. "
                "Give short, actionable steps and cite supporting document IDs in square "
                "brackets. Never request or expose a PIN, password, OTP, or full card number. "
                "If the context is insufficient, say so and recommend transfer to a human agent."
            ),
            input=f"Customer query:\n{query}\n\nSOP context:\n{context}",
        )
        answer = response.output_text.strip()
        self._record_telemetry(query, results, started)
        return answer, results

    def _record_telemetry(
        self, query: str, results: list[SearchResult], started: float
    ) -> None:
        if self.telemetry_path is None:
            return
        event = {
            "timestamp": datetime.now(UTC).isoformat(),
            "query": query,
            "top_k": len(results),
            "top_score": round(results[0].score, 4) if results else 0.0,
            "sources": [result.document.id for result in results],
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
            "model": self.model,
        }
        self.telemetry_path.parent.mkdir(parents=True, exist_ok=True)
        with self.telemetry_path.open("a", encoding="utf-8") as output:
            output.write(json.dumps(event) + "\n")


def load_documents(path: Path) -> list[Document]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [Document(**item) for item in payload]
