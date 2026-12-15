from fastapi import APIRouter, HTTPException
from .source import TABLE, Tiger
from api.registry.access import readiness

router = APIRouter()


@router.post("/api/connect")
def connect(body: dict):
    if body.get("consent") is not True or body.get("table") != TABLE:
        raise HTTPException(403)
    status = {"source": TABLE, "read": "unknown", "sample": 0, "tracking": readiness()}
    try:
        sample = Tiger().read(TABLE, 5, approved=True)
        status.update(read="verified", sample=len(sample), fields=list(sample.columns))
    except Exception as exc:
        status["error"] = type(exc).__name__
    return status
