from types import SimpleNamespace

from ivr_resolution.models import Document
from ivr_resolution.retrieval import HybridRetriever


class FakeEmbeddings:
    def create(self, *, model: str, input: list[str]) -> SimpleNamespace:
        vectors = []
        for text in input:
            lowered = text.lower()
            vectors.append([1.0, 0.0] if "card" in lowered else [0.0, 1.0])
        return SimpleNamespace(data=[SimpleNamespace(embedding=item) for item in vectors])


def test_hybrid_search_ranks_relevant_document_first() -> None:
    documents = [
        Document("CARD", "Lost card", "Block a stolen debit card", "cards"),
        Document("KYC", "Address update", "Upload proof of address", "account"),
    ]
    client = SimpleNamespace(embeddings=FakeEmbeddings())
    retriever = HybridRetriever(documents, client)  # type: ignore[arg-type]

    results = retriever.search("My card was stolen")

    assert results[0].document.id == "CARD"
    assert len(results) == 2


def test_dynamic_top_k_expands_for_broad_queries() -> None:
    assert HybridRetriever.dynamic_top_k("lost card", 10) == 3
    assert HybridRetriever.dynamic_top_k("How do I fix a card payment that was declined today?", 10) == 5

