"""CareMindAI API Router Package."""

from fastapi import APIRouter
from backend.api.appointments import router as appointments_router
from backend.api.chat import router as chat_router
from backend.api.health import router as health_router
from backend.api.predict import router as predict_router

api_router = APIRouter()

api_router.include_router(chat_router, prefix="/chat", tags=["Chat & Counseling"])
api_router.include_router(predict_router, prefix="/predict", tags=["ML Risk Assessment"])
api_router.include_router(appointments_router, prefix="/appointments", tags=["Room A104 Appointments"])
api_router.include_router(health_router, prefix="/health", tags=["System Health"])

__all__ = ["api_router"]
