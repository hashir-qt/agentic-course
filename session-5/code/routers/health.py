# Health router: a single liveness endpoint, grouped under "Health" in /docs.

from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health():
    return {"status": "ok"}
