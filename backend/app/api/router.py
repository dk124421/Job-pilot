"""
JobPilot AI — Main API Router
Registers all versioned endpoints.
"""
from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.profile import router as profile_router
from app.api.v1.endpoints.resumes import router as resumes_router
from app.api.v1.endpoints.jobs import router as jobs_router
from app.api.v1.endpoints.applications import router as applications_router
from app.api.v1.endpoints.recommendations import router as recommendations_router
from app.api.v1.endpoints.notifications import (
    router as notifications_router,
    analytics_router,
)
from app.api.v1.endpoints.discovery import router as discovery_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)
api_router.include_router(profile_router)
api_router.include_router(resumes_router)
api_router.include_router(jobs_router)
api_router.include_router(applications_router)
api_router.include_router(recommendations_router)
api_router.include_router(notifications_router)
api_router.include_router(analytics_router)
api_router.include_router(discovery_router)
