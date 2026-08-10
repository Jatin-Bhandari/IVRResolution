from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Sequence

from .models import Document, SearchResult

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text.lower())


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    numerator = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    return numerator / (left_norm * right_norm) if left_norm and right_norm else 0.0


class SOPRetriever:
    """Small in-memory BM25-style retriever for approved SOP content."""

    def __init__(
        self,
        documents: Sequence[Document],
    ) -> None:
        self.documents = list(documents)
        self._document_tokens = [
            tokenize(f"{doc.title} {doc.category} {doc.content}") for doc in self.documents
        ]

    def _lexical_scores(self, query: str) -> list[float]:
        query_terms = tokenize(query)
        document_count = len(self.documents)
        average_length = sum(map(len, self._document_tokens)) / max(document_count, 1)
        scores: list[float] = []
        for tokens in self._document_tokens:
            frequencies = Counter(tokens)
            score = 0.0
            for term in query_terms:
                frequency = frequencies[term]
                containing = sum(term in document for document in self._document_tokens)
                inverse_frequency = math.log(1 + (document_count - containing + 0.5) / (containing + 0.5))
                denominator = frequency + 1.2 * (0.25 + 0.75 * len(tokens) / average_length)
                score += inverse_frequency * (frequency * 2.2 / denominator) if frequency else 0.0
            scores.append(score)
        maximum = max(scores, default=0.0)
        return [score / maximum if maximum else 0.0 for score in scores]

    @staticmethod
    def dynamic_top_k(query: str, document_count: int) -> int:
        """Broader or question-like queries receive more context, capped at six chunks."""
        token_count = len(set(tokenize(query)))
        requested = 3 + int(token_count >= 8) + int(token_count >= 14 or "?" in query)
        return min(requested, 6, document_count)

    def search(self, query: str) -> list[SearchResult]:
        lexical_scores = self._lexical_scores(query)
        ranked = [
            SearchResult(
                document=document,
                score=lexical,
                lexical_score=lexical,
                semantic_score=0.0,
            )
            for document, lexical in zip(self.documents, lexical_scores, strict=True)
        ]
        ranked.sort(key=lambda result: result.score, reverse=True)
        return ranked[: self.dynamic_top_k(query, len(ranked))]
