from fastapi import APIRouter

from app.api import chunks, health, search

router = APIRouter(prefix="/api/v1")
router.include_router(health.router)
router.include_router(chunks.router)
router.include_router(search.router)
