from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.auth import get_current_user
from app.config import FACE_MATCH_THRESHOLD
from app.database import get_db
from app.services import face, storage
from app.utils import serialize

router = APIRouter(prefix="/api/face", tags=["face"])


@router.post("/search")
async def search_by_selfie(
    file: UploadFile = File(...),
    user=Depends(get_current_user),
):
    data = await file.read()
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(400, "Selfie muito grande")
    try:
        query = face.extract_embeddings(data)
    except Exception as exc:
        raise HTTPException(400, f"Falha ao processar selfie: {exc}")
    if not query:
        raise HTTPException(400, "Nenhum rosto detectado na selfie. Tente outra foto.")
    storage.save_selfie(user["_id"], data)
    db = get_db()
    matches = []
    async for emb in db.face_embeddings.find({}):
        score = face.best_match_score(query, emb.get("vectors") or [])
        if score >= FACE_MATCH_THRESHOLD:
            p = await db.photos.find_one({"_id": emb["photo_id"]})
            if not p or p.get("status") != "approved":
                continue
            d = serialize(p)
            d.pop("original_path", None)
            d["match_score"] = round(score, 3)
            g = await db.galleries.find_one({"_id": p["gallery_id"]})
            d["gallery_title"] = g["title"] if g else ""
            d["gallery_slug"] = g["slug"] if g else ""
            matches.append(d)
    matches.sort(key=lambda x: x["match_score"], reverse=True)
    return {"count": len(matches), "items": matches[:60], "threshold": FACE_MATCH_THRESHOLD}
