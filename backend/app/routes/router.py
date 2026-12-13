from fastapi import APIRouter

from app.routes.auth.router import router as auth_router
from app.routes.content.router import router as content_router
from app.routes.funds import router as funds_router
from app.routes.profile import router as profile_router
from app.routes.projects.router import router as projects_router
from app.routes.system.router import router as system_router
from app.routes.users import router as users_router

router = APIRouter(prefix="/api")
router.include_router(auth_router)
router.include_router(funds_router)
router.include_router(content_router)
router.include_router(projects_router)
router.include_router(system_router)
router.include_router(users_router)
router.include_router(profile_router)
