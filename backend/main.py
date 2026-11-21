"""CareMindAI - FastAPI Application Server Entrypoint.

University Student Mental Health Assessment & Support Platform (VKU)
Team: Ho Gia Bao, Le Trong Hoang, Pham Huynh Dang Khoa
Supervisor: Dr. Nguyen Si Thin
"""

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse

from backend.api import api_router

app = FastAPI(
    title="CareMindAI API",
    description=(
        "AI-driven Student Mental Health Assessment & Support Platform for "
        "Vietnam-Korea University of Information and Communication Technology (VKU).\n\n"
        "Integrates Machine Learning (LightGBM/XGBoost), Dual-mode RAG, "
        "Gemini 3.5 Flash Lite clinical reasoning, and Room A104 appointment booking."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Redirect /swagger and /swagger-ui aliases directly to /docs
@app.get("/swagger", include_in_schema=False)
@app.get("/swagger-ui", include_in_schema=False)
def redirect_to_swagger_docs():
    """Redirects common /swagger paths to FastAPI's interactive Swagger UI."""
    return RedirectResponse(url="/docs")

# Configure CORS Middleware for Frontend Access (Vite React: http://localhost:5173)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "*",  # Permissive for local development
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Router under /api
app.include_router(api_router, prefix="/api")


@app.get("/", tags=["Root"])
def root_info() -> JSONResponse:
    """Welcoming endpoint with service metadata and documentation links."""
    return JSONResponse({
        "app": "CareMindAI API",
        "institution": "Vietnam-Korea University of Information and Communication Technology (VKU)",
        "version": "1.0.0",
        "status": "operational",
        "documentation": "/docs",
        "endpoints": {
            "chat": "POST /api/chat",
            "chat_history": "GET /api/chat/history/{conversation_id}",
            "new_chat": "POST /api/chat/new",
            "predict": "POST /api/predict",
            "appointments": "POST /api/appointments",
            "health": "GET /api/health",
        },
    })


if __name__ == "__main__":
    import uvicorn
    print("\n" + "=" * 65)
    print("🚀 Starting CareMindAI FastAPI Server on http://0.0.0.0:8000")
    print("📖 Swagger API Documentation: http://localhost:8000/docs")
    print("=" * 65 + "\n")
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
