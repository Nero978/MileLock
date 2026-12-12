from fastapi import APIRouter

from app.routes.auth.router import router as auth_router
from app.routes.system.router import router as system_router

router = APIRouter(prefix="/api")
router.include_router(auth_router)
router.include_router(system_router)
