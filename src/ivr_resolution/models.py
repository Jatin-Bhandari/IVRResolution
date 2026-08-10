from dataclasses import dataclass


@dataclass(frozen=True)
class Document:
    id: str
    title: str
    content: str
    category: str
    source_url: str | None = None


@dataclass(frozen=True)
class SearchResult:
    document: Document
    score: float
    lexical_score: float
    semantic_score: float
