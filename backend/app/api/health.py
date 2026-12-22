from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class Health(BaseModel):
    app: str = "kiot-event-tracker"
    status: str = "ok"


@router.get("/health")
def health() -> Health:
    """Used by the start script to know when the app is ready."""
    return Health()
