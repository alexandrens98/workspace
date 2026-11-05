from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.auth import get_current_user, get_optional_user, require_role
from app.database import get_db
from app.services import face, storage
from app.utils import new_id, now, serialize

router = APIRouter(prefix="/api/photos", tags=["photos"])


@router.get("/favorites/mine")
async def my_favorites(user=Depends(get_current_user)):
    db = get_db()
    items = []
    async for fav in db.favorites.find({"user_id": user["_id"]}).sort("created_at", -1):
        p = await db.photos.find_one({"_id": fav["photo_id"]})
        if p:
            d = serialize(p)
            d.pop("original_path", None)
            items.append(d)
    return {"items": items}


@router.post("/upload")
async def upload_photos(
    gallery_id: str = Form(...),
    files: list[UploadFile] = File(...),
    user=Depends(require_role("photographer", "admin")),
):
    db = get_db()
    g = await db.galleries.find_one({"_id": gallery_id})
    if not g:
        raise HTTPException(404, "Galeria nao encontrada")
    if user["role"] != "admin" and g["photographer_id"] != user["_id"]:
        raise HTTPException(403, "Acesso negado")
    created = []
    for f in files[:40]:
        data = await f.read()
        if len(data) > 25 * 1024 * 1024:
            continue
        ext = (f.filename or "jpg").rsplit(".", 1)[-1].lower()
        if ext not in ("jpg", "jpeg", "png", "webp"):
            ext = "jpg"
        pid = new_id()
        original = storage.save_original(pid, data, ext)
        preview_url, thumb_url, w, h = storage.make_preview(pid, data)
        embeddings = []
        try:
            embeddings = face.extract_embeddings(data)
        except Exception:
            embeddings = []
        doc = {
            "_id": pid,
            "gallery_id": gallery_id,
            "photographer_id": g["photographer_id"],
            "filename": f.filename,
            "original_path": original,
            "preview_url": preview_url,
            "thumb_url": thumb_url,
            "width": w,
            "height": h,
            "price": g.get("price", 19.9),
            "status": "approved",
            "has_faces": len(embeddings) > 0,
            "sales_count": 0,
            "created_at": now(),
        }
        await db.photos.insert_one(doc)
        if embeddings:
            await db.face_embeddings.insert_one(
                {
                    "_id": new_id(),
                    "photo_id": pid,
                    "gallery_id": gallery_id,
                    "vectors": embeddings,
                    "created_at": now(),
                }
            )
        created.append(serialize(doc))
    return {"items": created, "count": len(created)}


@router.get("/{photo_id}")
async def get_photo(photo_id: str, user=Depends(get_optional_user)):
    db = get_db()
    p = await db.photos.find_one({"_id": photo_id})
    if not p:
        raise HTTPException(404, "Foto nao encontrada")
    data = serialize(p)
    data.pop("original_path", None)
    owned = False
    if user:
        owned = bool(
            await db.order_items.find_one(
                {"buyer_id": user["_id"], "photo_id": photo_id, "status": "paid"}
            )
        )
        if user["_id"] == p["photographer_id"] or user.get("role") == "admin":
            owned = True
    data["owned"] = owned
    gallery = await db.galleries.find_one({"_id": p["gallery_id"]})
    data["gallery"] = serialize(
        {
            "id": gallery["_id"],
            "title": gallery["title"],
            "slug": gallery["slug"],
            "sport": gallery["sport"],
            "event_name": gallery["event_name"],
            "price": gallery.get("price"),
        }
    ) if gallery else None
    return data


@router.get("/{photo_id}/download")
async def download_photo(photo_id: str, user=Depends(get_current_user)):
    db = get_db()
    p = await db.photos.find_one({"_id": photo_id})
    if not p:
        raise HTTPException(404, "Foto nao encontrada")
    allowed = (
        user["_id"] == p["photographer_id"]
        or user.get("role") == "admin"
        or await db.order_items.find_one(
            {"buyer_id": user["_id"], "photo_id": photo_id, "status": "paid"}
        )
    )
    if not allowed:
        raise HTTPException(403, "Compre a foto para baixar o original")
    path = storage.original_path(photo_id)
    if not path:
        raise HTTPException(404, "Arquivo original indisponivel")
    return FileResponse(
        path,
        filename=p.get("filename") or f"fotoarena-{photo_id}.jpg",
        media_type="image/jpeg",
    )


@router.post("/{photo_id}/favorite")
async def toggle_favorite(photo_id: str, user=Depends(get_current_user)):
    db = get_db()
    existing = await db.favorites.find_one(
        {"user_id": user["_id"], "photo_id": photo_id}
    )
    if existing:
        await db.favorites.delete_one({"_id": existing["_id"]})
        return {"favorited": False}
    await db.favorites.insert_one(
        {
            "_id": new_id(),
            "user_id": user["_id"],
            "photo_id": photo_id,
            "created_at": now(),
        }
    )
    return {"favorited": True}


@router.delete("/{photo_id}")
async def delete_photo(photo_id: str, user=Depends(require_role("photographer", "admin"))):
    db = get_db()
    p = await db.photos.find_one({"_id": photo_id})
    if not p:
        raise HTTPException(404, "Foto nao encontrada")
    if user["role"] != "admin" and p["photographer_id"] != user["_id"]:
        raise HTTPException(403, "Acesso negado")
    await db.photos.delete_one({"_id": photo_id})
    await db.face_embeddings.delete_many({"photo_id": photo_id})
    await db.favorites.delete_many({"photo_id": photo_id})
    storage.delete_photo_files(photo_id)
    return {"ok": True}
