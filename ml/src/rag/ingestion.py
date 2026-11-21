"""Knowledge Base Ingestion Pipeline with Contextual Chunking & Gemini Embeddings.

This script processes student mental health and campus institutional markdown documents,
applies Contextual Chunking (prepending document title and section hierarchy to preserve context),
generates 768-dimensional vector embeddings via Gemini embedding models, and seeds the records
into the PostgreSQL `knowledge_chunks` table.

Optimized for Gemini Free Tier:
- Batching: 50 chunks per API request (within Gemini's 100 requests/batch limit).
- Rate-limit protection: 35s polite pause between batches to prevent HTTP 429 quota exhaustion.
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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

# Knowledge Base directory
KNOWLEDGE_DIR = PROJECT_ROOT / "ml" / "src" / "rag" / "knowledge"

# Exact target factors mapping strictly matching dataset FEATURE_COLUMNS
DEFAULT_FACTOR_MAPPING: Dict[str, List[str]] = {
    # 1. Academic Pressure & Study Satisfaction
    "campus_vku/exam_rules.md": ["Academic Pressure"],
    "campus_vku/warning_help.md": ["Academic Pressure", "Study Satisfaction"],
    "campus_vku/counseling_room.md": ["Academic Pressure", "Study Satisfaction"],
    "exercises/study_stress.md": ["Academic Pressure", "Study Satisfaction"],
    "exercises/panic_relief.md": ["Academic Pressure"],

    # 2. Financial Stress
    "campus_vku/tuition_support.md": ["Financial Stress"],

    # 3. Work/Study Hours
    "exercises/focus_pomodoro.md": ["Work/Study Hours", "Academic Pressure"],
    "exercises/breathing.md": ["Work/Study Hours", "Academic Pressure"],
    "exercises/body_relax.md": ["Work/Study Hours"],

    # 4. Sleep Duration
    "exercises/sleep_guide.md": ["Sleep Duration"],

    # 5. Suicidal Thoughts / Emergency Crisis
    "emergency/hotlines.md": ["Have you ever had suicidal thoughts ?"],
    "emergency/safety_guide.md": ["Have you ever had suicidal thoughts ?"],
    "emergency/medical_centers.md": ["Have you ever had suicidal thoughts ?"],

    # 6. Dietary Habits
    "exercises/nutrition_guide.md": ["Dietary Habits"],
}


class ContextualMarkdownParser:
    """Parses Markdown documents into contextualized chunks with hierarchical metadata."""

    @staticmethod
    def parse_file(file_path: Path) -> List[Dict[str, Any]]:
        """Parses a markdown file by headers, generating contextual chunks."""
        text = file_path.read_text(encoding="utf-8")
        rel_path = file_path.relative_to(KNOWLEDGE_DIR).as_posix()
        category = file_path.parent.name
        file_name = file_path.name

        # Try using langchain_text_splitters if available
        try:
            from langchain_text_splitters import MarkdownHeaderTextSplitter

            headers_to_split = [
                ("#", "title"),
                ("##", "section"),
                ("###", "subsection"),
            ]
            splitter = MarkdownHeaderTextSplitter(
                headers_to_split_on=headers_to_split,
                strip_headers=True,
            )
            raw_docs = splitter.split_text(text)
            chunks: List[Dict[str, Any]] = []

            for doc in raw_docs:
                meta = doc.metadata
                title = meta.get("title", "")
                section = meta.get("section", "")
                subsection = meta.get("subsection", "")
                body = doc.page_content.strip()

                if not body:
                    continue

                # Contextual Chunking: Prepend document title and section breadcrumb
                contextual_content = ContextualMarkdownParser.build_contextual_text(
                    title=title,
                    section=section,
                    subsection=subsection,
                    raw_text=body,
                )

                chunk_metadata = {
                    "file_name": file_name,
                    "relative_path": rel_path,
                    "category": category,
                    "title": title,
                    "section": section,
                    "subsection": subsection,
                    "target_factors": DEFAULT_FACTOR_MAPPING.get(rel_path, []),
                    "word_count": len(contextual_content.split()),
                    "char_count": len(contextual_content),
                }

                chunks.append({
                    "content": contextual_content,
                    "metadata": chunk_metadata,
                })

            return chunks

        except ImportError:
            # Clean fallback when langchain-text-splitters is not yet installed
            return ContextualMarkdownParser._fallback_parse(
                text=text,
                file_name=file_name,
                rel_path=rel_path,
                category=category,
            )

    @staticmethod
    def _fallback_parse(
        text: str, file_name: str, rel_path: str, category: str
    ) -> List[Dict[str, Any]]:
        """Built-in regex/line parser when langchain_text_splitters is absent."""
        lines = text.splitlines()
        doc_title = ""
        current_section = ""
        current_subsection = ""
        current_lines: List[str] = []
        raw_sections: List[Tuple[str, str, str, str]] = []

        for line in lines:
            if line.startswith("# ") and not doc_title:
                doc_title = line[2:].strip()
            elif line.startswith("## "):
                if current_lines:
                    body = "\n".join(current_lines).strip()
                    if body:
                        raw_sections.append(
                            (doc_title, current_section, current_subsection, body)
                        )
                    current_lines = []
                current_section = line[3:].strip()
                current_subsection = ""
            elif line.startswith("### "):
                if current_lines:
                    body = "\n".join(current_lines).strip()
                    if body:
                        raw_sections.append(
                            (doc_title, current_section, current_subsection, body)
                        )
                    current_lines = []
                current_subsection = line[4:].strip()
            else:
                current_lines.append(line)

        if current_lines:
            body = "\n".join(current_lines).strip()
            if body:
                raw_sections.append((doc_title, current_section, current_subsection, body))

        chunks: List[Dict[str, Any]] = []
        for title, sec, subsec, body in raw_sections:
            contextual_content = ContextualMarkdownParser.build_contextual_text(
                title=title, section=sec, subsection=subsec, raw_text=body
            )
            chunks.append({
                "content": contextual_content,
                "metadata": {
                    "file_name": file_name,
                    "relative_path": rel_path,
                    "category": category,
                    "title": title,
                    "section": sec,
                    "subsection": subsec,
                    "target_factors": DEFAULT_FACTOR_MAPPING.get(rel_path, []),
                    "word_count": len(contextual_content.split()),
                    "char_count": len(contextual_content),
                },
            })

        return chunks

    @staticmethod
    def build_contextual_text(
        title: str, section: str, subsection: str, raw_text: str
    ) -> str:
        """Applies Contextual Chunking by prepending document metadata headers."""
        headers: List[str] = []
        if title:
            headers.append(f"[TÀI LIỆU: {title}]")
        if section:
            headers.append(f"[MỤC: {section}]")
        if subsection:
            headers.append(f"[TIỂU MỤC: {subsection}]")

        context_prefix = "\n".join(headers)
        return f"{context_prefix}\n\n{raw_text.strip()}"


class GeminiEmbedder:
    """Handles text embeddings via Google Gemini embedding models."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        self.requested_model = model
        self.active_model: Optional[str] = None
        self.dimension = 768

    def validate_api_key(self) -> None:
        """Ensures a valid Gemini API key is provided."""
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            raise ValueError(
                "[Auth Error] GEMINI_API_KEY is not configured in .env!\n"
                "Please open .env and replace 'your_gemini_api_key_here' with your Google Gemini API key.\n"
                "You can get a free key at: https://aistudio.google.com/app/apikey\n"
                "Tip: You can test parsing without an API key using: python -m ml.src.rag.ingestion --dry-run"
            )

    def detect_model(self) -> str:
        """Auto-detects the supported embedding model for the configured API key."""
        if self.active_model:
            return self.active_model

        if self.requested_model:
            self.active_model = self.requested_model
            return self.active_model

        self.validate_api_key()
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models?key={self.api_key}"
            res = requests.get(url, timeout=10)
            if res.status_code == 200:
                models = [
                    m.get("name", "").replace("models/", "")
                    for m in res.json().get("models", [])
                ]
                # Prioritize text-embedding-004, then gemini-embedding-001
                if "text-embedding-004" in models:
                    self.active_model = "text-embedding-004"
                elif "gemini-embedding-001" in models:
                    self.active_model = "gemini-embedding-001"
                else:
                    embed_candidates = [m for m in models if "embed" in m]
                    self.active_model = (
                        embed_candidates[0] if embed_candidates else "gemini-embedding-001"
                    )
            else:
                self.active_model = "gemini-embedding-001"
        except Exception:
            self.active_model = "gemini-embedding-001"

        return self.active_model

    def embed_batch(
        self,
        texts: List[str],
        batch_size: int = 50,
        delay_seconds: float = 35.0,
    ) -> List[List[float]]:
        """Generates 768-dimensional embeddings for a list of texts in batches with rate-limit protection."""
        self.validate_api_key()
        model_name = self.detect_model()
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:batchEmbedContents"
            f"?key={self.api_key}"
        )
        all_embeddings: List[List[float]] = []
        total_texts = len(texts)
        total_batches = (total_texts + batch_size - 1) // batch_size

        print(f"      • Config: {total_texts} texts split into {total_batches} batch(es) (size: {batch_size}, wait: {delay_seconds}s)")

        for b_idx in range(total_batches):
            start_i = b_idx * batch_size
            end_i = min(start_i + batch_size, total_texts)
            batch = texts[start_i:end_i]

            print(f"      • Processing Batch {b_idx + 1}/{total_batches} ({len(batch)} items: index {start_i}..{end_i - 1})...")

            payload = {
                "requests": [
                    {
                        "model": f"models/{model_name}",
                        "content": {"parts": [{"text": text}]},
                        "outputDimensionality": self.dimension,
                    }
                    for text in batch
                ]
            }

            for attempt in range(4):
                try:
                    resp = requests.post(
                        url,
                        json=payload,
                        headers={"Content-Type": "application/json"},
                        timeout=45,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        batch_vectors = [item["values"] for item in data["embeddings"]]
                        all_embeddings.extend(batch_vectors)
                        print(f"        ✓ Batch {b_idx + 1} succeeded: received {len(batch_vectors)} vectors.")
                        break
                    elif resp.status_code == 429:
                        wait_sec = 10 * (attempt + 1)
                        print(f"        [Rate Limit] 429 Too Many Requests. Retrying in {wait_sec}s...")
                        time.sleep(wait_sec)
                    else:
                        raise RuntimeError(
                            f"Gemini API returned error {resp.status_code}: {resp.text}"
                        )
                except requests.RequestException as e:
                    if attempt == 3:
                        raise RuntimeError(f"Network error connecting to Gemini API: {e}")
                    time.sleep(3)

            # If there are more batches remaining, sleep to protect Free Tier limits
            if b_idx < total_batches - 1:
                print(f"      ⏱ [Free Tier Protection] Sleeping {delay_seconds:.0f}s before sending next batch...")
                time.sleep(delay_seconds)

        return all_embeddings


def run_ingestion(
    dry_run: bool = False,
    reset: bool = True,
    batch_size: int = 50,
    delay_seconds: float = 35.0,
    model: Optional[str] = None,
) -> None:
    """Traverses knowledge directory, parses contextual chunks, embeds, and seeds into PostgreSQL."""
    print("=" * 65)
    print(" CareMindAI - Knowledge Base Ingestion (Contextual Chunking)")
    print("=" * 65)
    print(f"Target Knowledge Dir : {KNOWLEDGE_DIR}")
    print(f"Execution Mode       : {'DRY RUN (No API / No DB writes)' if dry_run else 'LIVE INGESTION'}")
    print(f"Reset Existing Chunks: {reset}")
    print(f"Batch Size           : {batch_size} chunks/call")
    print(f"Batch Delay          : {delay_seconds}s (Free Tier Safe)")
    print("-" * 65)

    if not KNOWLEDGE_DIR.exists():
        raise FileNotFoundError(f"Knowledge directory does not exist: {KNOWLEDGE_DIR}")

    # Gather all markdown files
    md_files = sorted(list(KNOWLEDGE_DIR.glob("**/*.md")))
    print(f"[1/4] Found {len(md_files)} Markdown files across domains.")

    # Parse and contextualize all chunks
    all_chunks: List[Dict[str, Any]] = []
    category_counts: Dict[str, int] = {}

    for md_file in md_files:
        chunks = ContextualMarkdownParser.parse_file(md_file)
        all_chunks.extend(chunks)
        category = md_file.parent.name
        category_counts[category] = category_counts.get(category, 0) + len(chunks)

    print(f"[2/4] Generated {len(all_chunks)} contextual chunks:")
    for cat, count in category_counts.items():
        print(f"      • {cat:<15}: {count} chunks")

    # Sample preview of contextual chunking
    if all_chunks:
        sample = all_chunks[0]
        print("-" * 65)
        print("🔍 Contextual Chunk Sample Preview (First 350 chars):")
        print("-" * 65)
        print(sample["content"][:350] + "...\n")
        print(f"Metadata: {json.dumps(sample['metadata'], ensure_ascii=False, indent=2)}")
        print("-" * 65)

    if dry_run:
        print("[Dry Run Complete] All documents parsed and contextualized successfully!")
        print("To seed into PostgreSQL, run without --dry-run after configuring GEMINI_API_KEY in .env.")
        return

    # Generate Embeddings via Gemini embedding model with Free Tier protection
    embedder = GeminiEmbedder(model=model)
    active_model = embedder.detect_model()
    print(f"[3/4] Generating embeddings using Gemini model '{active_model}' (dim: 768) for {len(all_chunks)} chunks...")
    texts_to_embed = [chunk["content"] for chunk in all_chunks]

    start_time = time.time()
    embeddings = embedder.embed_batch(
        texts=texts_to_embed,
        batch_size=batch_size,
        delay_seconds=delay_seconds,
    )
    elapsed = time.time() - start_time
    print(f"      ✓ Successfully generated {len(embeddings)} vectors in {elapsed:.2f}s.")

    # Seed into PostgreSQL Database
    print(f"[4/4] Writing chunks to PostgreSQL database table `knowledge_chunks`...")
    db = SessionLocal()
    try:
        if reset:
            deleted = db.query(KnowledgeChunk).delete()
            print(f"      • Reset: Removed {deleted} previous chunks from `knowledge_chunks`.")

        for chunk_data, vector in zip(all_chunks, embeddings):
            chunk_record = KnowledgeChunk(
                content=chunk_data["content"],
                metadata_info=chunk_data["metadata"],
                embedding=vector,
            )
            db.add(chunk_record)

        db.commit()
        total_in_db = db.query(KnowledgeChunk).count()
        print(f"[DB Success] Successfully committed {len(all_chunks)} chunks! Total in DB: {total_in_db}")

    except Exception as exc:
        db.rollback()
        print(f"[DB Error] Failed to write chunks to database: {exc}", file=sys.stderr)
        raise exc
    finally:
        db.close()

    print("=" * 65)
    print(" CareMindAI Knowledge Base ingestion finished successfully!")
    print("=" * 65)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="CareMindAI Knowledge Base Ingestion Pipeline (Contextual Chunking & Gemini Vector DB)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate chunking and contextual formatting without calling Gemini API or writing to DB.",
    )
    parser.add_argument(
        "--no-reset",
        action="store_true",
        help="Do not clear existing knowledge chunks in DB before indexing (default clears previous).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=50,
        help="Batch size for embedding requests (default: 50 items per call).",
    )
    parser.add_argument(
        "--batch-delay",
        type=float,
        default=35.0,
        help="Delay in seconds between batches to protect Gemini Free Tier quota (default: 35.0s).",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Override Gemini embedding model (e.g. gemini-embedding-001 or text-embedding-004).",
    )

    args = parser.parse_args()
    run_ingestion(
        dry_run=args.dry_run,
        reset=not args.no_reset,
        batch_size=args.batch_size,
        delay_seconds=args.batch_delay,
        model=args.model,
    )


if __name__ == "__main__":
    main()
