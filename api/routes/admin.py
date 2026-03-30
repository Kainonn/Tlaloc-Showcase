"""Admin routes placeholder."""

from fastapi import APIRouter

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/status")
def admin_status() -> dict[str, str]:
    """Placeholder admin route for future internal operations."""
    return {"status": "pending"}
