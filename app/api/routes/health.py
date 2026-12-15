from fastapi import APIRouter, HTTPException

from app.db.session import check_db_connection

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    """Return service health status."""
    return {"status": "ok"}


@router.get("/health/db")
def db_health_check() -> dict[str, str]:
    """Return PostgreSQL connection status."""
    try:
        db_status = check_db_connection()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unreachable") from exc
    return {"database": db_status}
