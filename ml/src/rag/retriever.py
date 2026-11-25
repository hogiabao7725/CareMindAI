"""Knowledge Base Retriever Engine for CareMindAI.

Provides dual-mode knowledge retrieval from PostgreSQL:
1. Semantic Vector Search: Cosine similarity comparison between query vector and chunk embeddings.
2. Prescription Factor Filtering: Queries chunks by ML-predicted risk factors (top_factors) with optional semantic re-ranking.
3. Emergency Crisis Retrieval: Instant retrieval of 24/7 hotlines and safety plans for high-risk alerts.
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import requests
from dotenv import load_dotenv

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Load environment variables strictly from .env
load_dotenv(PROJECT_ROOT / ".env")

from backend.db.models import KnowledgeChunk
from backend.db.session import SessionLocal
from ml.src.rag.ingestion import GeminiEmbedder
try:
    from langfuse import observe
except Exception:
    def observe(*args, **kwargs):
        def decorator(fn):
            return fn
        return decorator


def compute_cosine_similarity(v1: List[float], v2: List[float]) -> float:
    """Calculates cosine similarity between two float vectors."""
    a = np.array(v1, dtype=np.float32)
    b = np.array(v2, dtype=np.float32)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))


class KnowledgeRetriever:
    """Retrieves relevant mental health and campus guidelines from PostgreSQL."""

    def __init__(self, api_key: Optional[str] = None):
        self.embedder = GeminiEmbedder(api_key=api_key)

    def embed_query(self, query_text: str) -> List[float]:
        """Embeds a single search query into 768 dimensions via Gemini."""
        query_text = query_text.strip()
        if not query_text:
            return [0.0] * 768
        vectors = self.embedder.embed_batch([query_text], batch_size=1, delay_seconds=0.0)
        return vectors[0]

    @observe(name="Campus Knowledge Retrieval (RAG)")
    def retrieve_by_semantic(
        self,
        query: str,
        top_k: int = 3,
        category: Optional[str] = None,
        min_score: float = 0.30,
    ) -> List[Dict[str, Any]]:
        """Searches PostgreSQL chunks using Cosine Vector Similarity.

        Args:
            query: User search query or synthesized problem text.
            top_k: Maximum number of chunks to return (default: 3).
            category: Optional filter by category ('exercises', 'campus_vku', 'emergency').
            min_score: Minimum cosine similarity threshold (default: 0.30).

        Returns:
            List of chunk dictionaries sorted by descending relevance score.
        """
        query_vector = self.embed_query(query)

        db = SessionLocal()
        try:
            chunks_query = db.query(KnowledgeChunk)
            all_chunks = chunks_query.all()

            scored_candidates: List[Tuple[float, KnowledgeChunk]] = []
            for chunk in all_chunks:
                meta = chunk.metadata_info or {}
                if category and meta.get("category") != category:
                    continue

                sim_score = compute_cosine_similarity(query_vector, chunk.embedding)
                if sim_score >= min_score:
                    scored_candidates.append((sim_score, chunk))

            # Sort by similarity score descending
            scored_candidates.sort(key=lambda x: x[0], reverse=True)
            top_results = scored_candidates[:top_k]

            results: List[Dict[str, Any]] = []
            for score, chunk in top_results:
                meta = chunk.metadata_info or {}
                results.append({
                    "id": chunk.id,
                    "score": round(score, 4),
                    "title": meta.get("title", ""),
                    "section": meta.get("section", ""),
                    "subsection": meta.get("subsection", ""),
                    "category": meta.get("category", ""),
                    "file_name": meta.get("file_name", ""),
                    "target_factors": meta.get("target_factors", []),
                    "content": chunk.content,
                })

            return results

        finally:
            db.close()

    @observe(name="Prescriptive Knowledge Retrieval (RAG)")
    def retrieve_by_factors(
        self,
        factors: List[str],
        query: Optional[str] = None,
        top_k_per_factor: int = 1,
    ) -> List[Dict[str, Any]]:
        """Prescription RAG: Fetches chunks corresponding to ML-predicted risk factors.

        If a query is provided, candidate chunks for each factor are re-ranked using
        cosine similarity to pick the most contextually relevant chunk.

        Args:
            factors: List of factor names (e.g. ['Academic Pressure', 'Sleep Duration']).
            query: Optional contextual query text for semantic re-ranking.
            top_k_per_factor: Number of chunks to select per factor (default: 1).

        Returns:
            Combined list of prescribed chunk dictionaries.
        """
        if not factors:
            return []

        query_vector = self.embed_query(query) if query else None

        db = SessionLocal()
        try:
            all_chunks = db.query(KnowledgeChunk).all()
            selected_chunks: List[Dict[str, Any]] = []
            seen_chunk_ids = set()

            for factor in factors:
                factor_clean = factor.strip()
                candidates: List[Tuple[float, KnowledgeChunk]] = []

                for chunk in all_chunks:
                    if chunk.id in seen_chunk_ids:
                        continue

                    meta = chunk.metadata_info or {}
                    chunk_factors = meta.get("target_factors", [])
                    if factor_clean in chunk_factors:
                        score = (
                            compute_cosine_similarity(query_vector, chunk.embedding)
                            if query_vector
                            else 1.0
                        )
                        candidates.append((score, chunk))

                # Re-rank candidate chunks for this factor
                candidates.sort(key=lambda x: x[0], reverse=True)
                top_for_factor = candidates[:top_k_per_factor]

                for score, chunk in top_for_factor:
                    seen_chunk_ids.add(chunk.id)
                    meta = chunk.metadata_info or {}
                    selected_chunks.append({
                        "id": chunk.id,
                        "prescribed_for_factor": factor_clean,
                        "score": round(score, 4) if query_vector else None,
                        "title": meta.get("title", ""),
                        "section": meta.get("section", ""),
                        "subsection": meta.get("subsection", ""),
                        "category": meta.get("category", ""),
                        "file_name": meta.get("file_name", ""),
                        "target_factors": meta.get("target_factors", []),
                        "content": chunk.content,
                    })

            return selected_chunks

        finally:
            db.close()

    def retrieve_emergency(self, top_k: int = 2) -> List[Dict[str, Any]]:
        """Instantly retrieves crisis intervention documents (hotlines, safety guidelines)."""
        emergency_factor = "Have you ever had suicidal thoughts ?"

        db = SessionLocal()
        try:
            all_chunks = db.query(KnowledgeChunk).all()
            emergency_chunks: List[Dict[str, Any]] = []

            for chunk in all_chunks:
                meta = chunk.metadata_info or {}
                if emergency_factor in meta.get("target_factors", []):
                    emergency_chunks.append({
                        "id": chunk.id,
                        "title": meta.get("title", ""),
                        "section": meta.get("section", ""),
                        "category": meta.get("category", ""),
                        "file_name": meta.get("file_name", ""),
                        "target_factors": meta.get("target_factors", []),
                        "content": chunk.content,
                    })

            # Prioritize hotlines.md first, then safety_guide.md
            emergency_chunks.sort(
                key=lambda x: 0 if "hotlines" in x["file_name"] else 1
            )
            return emergency_chunks[:top_k]

        finally:
            db.close()

    @staticmethod
    def format_chunks_for_prompt(chunks: List[Dict[str, Any]]) -> str:
        """Formats retrieved chunks into a clean, structured context string for LLM prompts."""
        if not chunks:
            return ""

        formatted_parts: List[str] = [
            "=== TÀI LIỆU HỖ TRỢ TRÍCH XUẤT TỪ CƠ SỞ TRI THỨC VKU ==="
        ]

        for i, c in enumerate(chunks, 1):
            title = c.get("title", "Tài liệu")
            sec = c.get("section", "")
            header = f"[Tài liệu #{i}]: {title}"
            if sec:
                header += f" > {sec}"
            formatted_parts.append(f"\n{header}\n{c.get('content', '').strip()}")

        formatted_parts.append(
            "\n========================================================"
        )
        return "\n".join(formatted_parts)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="CareMindAI Knowledge Retrieval Self-Test CLI"
    )
    parser.add_argument(
        "query",
        type=str,
        nargs="?",
        default="Em bị điểm F môn Lập trình thì kỳ sau làm sao để gỡ điểm ở VKU?",
        help="Search query text for testing retrieval.",
    )
    parser.add_argument(
        "--mode",
        choices=["semantic", "factors", "emergency"],
        default="semantic",
        help="Retrieval mode: semantic (default), factors, or emergency.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=3,
        help="Number of chunks to retrieve (default: 3).",
    )
    parser.add_argument(
        "--factors",
        type=str,
        nargs="+",
        default=["Academic Pressure", "Sleep Duration"],
        help="Target factors when testing --mode factors (default: Academic Pressure Sleep Duration).",
    )

    args = parser.parse_args()

    print("=" * 65)
    print(" CareMindAI - Knowledge Retrieval Verification")
    print("=" * 65)
    print(f"Mode : {args.mode.upper()}")
    print(f"Top K: {args.top_k}")

    retriever = KnowledgeRetriever()

    if args.mode == "semantic":
        print(f"Query: \"{args.query}\"")
        print("-" * 65)
        start_t = time.time()
        results = retriever.retrieve_by_semantic(args.query, top_k=args.top_k)
        elapsed = time.time() - start_t
        print(f"Found {len(results)} chunks in {elapsed:.3f}s:\n")

        for idx, res in enumerate(results, 1):
            print(f"[{idx}] Score: {res['score']} | {res['title']}")
            print(f"    Mục: {res['section']}")
            print(f"    File: {res['file_name']} (Category: {res['category']})")
            print(f"    Factors: {res['target_factors']}")
            preview = res['content'].replace('\n', ' ')[:150]
            print(f"    Preview: {preview}...\n")

    elif args.mode == "factors":
        print(f"Prescribed Factors: {args.factors}")
        print(f"Query context     : \"{args.query}\"")
        print("-" * 65)
        start_t = time.time()
        results = retriever.retrieve_by_factors(
            factors=args.factors,
            query=args.query,
            top_k_per_factor=1,
        )
        elapsed = time.time() - start_t
        print(f"Prescribed {len(results)} chunks in {elapsed:.3f}s:\n")

        for idx, res in enumerate(results, 1):
            print(f"[{idx}] For Factor: {res.get('prescribed_for_factor')} | Score: {res.get('score')}")
            print(f"    Tài liệu  : {res['title']} > {res['section']}")
            print(f"    File      : {res['file_name']}")
            preview = res['content'].replace('\n', ' ')[:150]
            print(f"    Preview   : {preview}...\n")

    elif args.mode == "emergency":
        print("Trigger: Crisis / Emergency Red Alert (Suicidal Thoughts)")
        print("-" * 65)
        start_t = time.time()
        results = retriever.retrieve_emergency(top_k=args.top_k)
        elapsed = time.time() - start_t
        print(f"Retrieved {len(results)} emergency chunks in {elapsed:.3f}s:\n")

        for idx, res in enumerate(results, 1):
            print(f"[{idx}] {res['title']} > {res['section']}")
            print(f"    File: {res['file_name']}")
            preview = res['content'].replace('\n', ' ')[:150]
            print(f"    Preview: {preview}...\n")

    # Sample formatted prompt preview
    if results:
        print("-" * 65)
        print("Prompt Context Injection Preview:")
        print("-" * 65)
        print(retriever.format_chunks_for_prompt(results)[:450] + "...\n")


if __name__ == "__main__":
    main()
