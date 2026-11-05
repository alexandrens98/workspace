from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.config import STORAGE_DIR

router = APIRouter(prefix="/api/media", tags=["media"])


@router.get("/{kind}/{filename}")
async def media(kind: str, filename: str):
    if kind not in ("previews", "avatars") or ".." in filename or "/" in filename:
        raise HTTPException(404, "Nao encontrado")
    path = STORAGE_DIR / kind / filename
    if not path.exists():
        raise HTTPException(404, "Arquivo nao encontrado")
    return FileResponse(path, media_type="image/jpeg")
