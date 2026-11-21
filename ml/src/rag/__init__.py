"""CareMindAI RAG (Retrieval-Augmented Generation) package."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ml.src.rag.ingestion import GeminiEmbedder, run_ingestion
    from ml.src.rag.retriever import KnowledgeRetriever

__all__ = [
    "run_ingestion",
    "GeminiEmbedder",
    "KnowledgeRetriever",
]


def __getattr__(name: str):
    if name in ("run_ingestion", "GeminiEmbedder"):
        from ml.src.rag import ingestion
        return getattr(ingestion, name)
    if name == "KnowledgeRetriever":
        from ml.src.rag import retriever
        return getattr(retriever, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
