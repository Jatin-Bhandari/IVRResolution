from ivr_resolution.models import Document
from ivr_resolution.retrieval import SOPRetriever


def test_sop_search_ranks_relevant_document_first() -> None:
    documents = [
        Document("CARD", "Lost card", "Block a stolen debit card", "cards"),
        Document("KYC", "Address update", "Upload proof of address", "account"),
    ]
    retriever = SOPRetriever(documents)

    results = retriever.search("My card was stolen")

    assert results[0].document.id == "CARD"
    assert len(results) == 2


def test_dynamic_top_k_expands_for_broad_queries() -> None:
    assert SOPRetriever.dynamic_top_k("lost card", 10) == 3
    assert SOPRetriever.dynamic_top_k("How do I fix a card payment that was declined today?", 10) == 5
