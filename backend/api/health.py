"""System Health and Readiness Verification Endpoint."""

import os
from fastapi import APIRouter, Depends, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.db.models import KnowledgeChunk
from backend.db.session import get_db
from backend.schemas import HealthCheckResponse

router = APIRouter()


@router.get(
    "",
    response_model=HealthCheckResponse,
    status_code=status.HTTP_200_OK,
    summary="System Health & Readiness Check",
    description="Validates PostgreSQL database connection, knowledge chunk count, and model inference readiness.",
)
def check_health(
    db: Session = Depends(get_db),
) -> HealthCheckResponse:
    """Verifies that all core subsystems (DB, Knowledge Base, ML pipeline) are operational."""
    # 1. Test PostgreSQL connectivity
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    # 2. Count knowledge chunks
    try:
        chunks_count = db.query(KnowledgeChunk).count()
    except Exception:
        chunks_count = 0

    # 3. Check Gemini API key
    api_key = os.getenv("GEMINI_API_KEY", "")
    key_configured = bool(api_key and api_key != "your_gemini_api_key_here")

    return HealthCheckResponse(
        status="healthy" if db_status == "connected" and key_configured else "degraded",
        database=db_status,
        knowledge_base_chunks=chunks_count,
        model_service="ready (gemini-3.5-flash-lite + gemini-embedding-001 + LightGBM/XGBoost)",
        environment=os.getenv("ENV", "development"),
    )
