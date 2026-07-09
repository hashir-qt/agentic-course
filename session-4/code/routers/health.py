# Health router: a single liveness endpoint. Grouped under the "Health" tag in /docs.

from fastapi import APIRouter                       # APIRouter = a group of routes you attach to the app

router = APIRouter(tags=["Health"])                 # every route here shows under "Health" in /docs


@router.get("/health")
async def health():
    return {"status": "ok"}
