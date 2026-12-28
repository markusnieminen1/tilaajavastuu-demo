from fastapi import APIRouter

from app.api import health, questions, runs

router = APIRouter(prefix="/api/v1")
router.include_router(health.router)
router.include_router(runs.router)
router.include_router(questions.router)
