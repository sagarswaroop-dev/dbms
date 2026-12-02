from fastapi import APIRouter
from app.db.database import db
from app.schemas.inventory import HealthResponse

router = APIRouter(prefix="/api", tags=["System"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> dict:
    """Return database engine connectivity and live inventory summary counts."""
    return db.get_health()
