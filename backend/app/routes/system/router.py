from fastapi import APIRouter

from app.routes.system import service

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict[str, str]:
    return service.get_health()


@router.get("/ready")
def readiness() -> dict[str, str]:
    return service.get_readiness()
