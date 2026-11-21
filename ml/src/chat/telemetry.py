"""Langfuse Telemetry & Observability Integration for CareMindAI.

Enables full trace visibility on Langfuse Cloud:
- Intent Classification & Safety Gate
- Vector Knowledge Retrieval (RAG)
- Depression Machine Learning Screening
- Gemini 3.5 Flash Lite Empathetic LLM Response
"""

import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env")

try:
    from langfuse import Langfuse, observe

    if os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"):
        langfuse_client = Langfuse()
    else:
        langfuse_client = None
except Exception:
    langfuse_client = None

    def observe(*args, **kwargs):
        def decorator(fn):
            return fn
        return decorator


def flush_telemetry() -> None:
    """Flushes queued trace events to Langfuse Cloud."""
    if langfuse_client:
        try:
            langfuse_client.flush()
        except Exception:
            pass
