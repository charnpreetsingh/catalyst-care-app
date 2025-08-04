from fastapi import APIRouter

from app.api.routes import items, login, private, users, utils, hospitals, surveys, feedback, visits
from app.core.config import settings

api_router = APIRouter()
api_router.include_router(login.router)
api_router.include_router(users.router)
api_router.include_router(utils.router)
api_router.include_router(items.router)
api_router.include_router(hospitals.router, prefix="/hospitals")
api_router.include_router(surveys.router, prefix="/surveys")
api_router.include_router(feedback.router, prefix="/feedback")
api_router.include_router(visits.router, prefix="/visits")


if settings.ENVIRONMENT == "local":
    api_router.include_router(private.router)
