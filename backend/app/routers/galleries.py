from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.auth import get_optional_user, require_role
from app.database import get_db
from app.services import storage
from app.utils import new_id, now, serialize, slugify

router = APIRouter(prefix="/api/galleries", tags=["galleries"])

SPORTS = [
    "Futebol",
    "Futsal",
    "Volei",
    "Basquete",
    "Tenis",
    "Corrida",
    "Natacao",
    "Ciclismo",
    "Jiu-Jitsu",
    "Boxe",
    "Rugby",
    "Handebol",
    "Atletismo",
    "Surf",
    "Skate",
    "Outro",
]


class GalleryIn(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = ""
    sport: str
    event_name: str
    team: str = ""
    location: str = ""
    event_date: str
    price: float = Field(ge=0, default=19.90)


async def _unique_gallery_slug(base: str) -> str:
    db = get_db()
    slug = slugify(base)
    n = 0
    while await db.galleries.find_one({"slug": slug}):
        n += 1
        slug = f"{slugify(base)}-{n}"
    return slug


def _parse_date(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception:
        return datetime.strptime(value[:10], "%Y-%m-%d")


@router.get("/sports")
async def list_sports():
    return {"sports": SPORTS}


@router.get("/mine/list")
async def my_galleries(user=Depends(require_role("photographer", "admin"))):
    db = get_db()
    items = []
    cursor = db.galleries.find({"photographer_id": user["_id"]}).sort("created_at", -1)
    async for g in cursor:
        g["photo_count"] = await db.photos.count_documents({"gallery_id": g["_id"]})
        items.append(serialize(g))
    return {"items": items}


@router.get("")
async def search_galleries(
    q: str | None = None,
    sport: str | None = None,
    team: str | None = None,
    location: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    photographer_id: str | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(12, ge=1, le=48),
    user=Depends(get_optional_user),
):
    db = get_db()
    filt: dict = {"status": "published"}
    if q:
        filt["$or"] = [
            {"title": {"$regex": q, "$options": "i"}},
            {"event_name": {"$regex": q, "$options": "i"}},
            {"team": {"$regex": q, "$options": "i"}},
            {"location": {"$regex": q, "$options": "i"}},
        ]
    if sport:
        filt["sport"] = sport
    if team:
        filt["team"] = {"$regex": team, "$options": "i"}
    if location:
        filt["location"] = {"$regex": location, "$options": "i"}
    if photographer_id:
        filt["photographer_id"] = photographer_id
    if date_from or date_to:
        rng = {}
        if date_from:
            rng["$gte"] = _parse_date(date_from)
        if date_to:
            rng["$lte"] = _parse_date(date_to)
        filt["event_date"] = rng

    total = await db.galleries.count_documents(filt)
    cursor = (
        db.galleries.find(filt)
        .sort([("event_date", -1)])
        .skip((page - 1) * limit)
        .limit(limit)
    )
    items = []
    async for g in cursor:
        cover = await db.photos.find_one(
            {"gallery_id": g["_id"], "status": "approved"},
            sort=[("created_at", 1)],
        )
        g["cover_url"] = cover["thumb_url"] if cover else ""
        g["photo_count"] = await db.photos.count_documents(
            {"gallery_id": g["_id"], "status": "approved"}
        )
        photographer = await db.users.find_one({"_id": g["photographer_id"]})
        g["photographer"] = {
            "id": photographer["_id"],
            "name": photographer["name"],
            "slug": photographer.get("slug"),
            "avatar": photographer.get("avatar", ""),
        } if photographer else None
        items.append(serialize(g))
    return {"items": items, "total": total, "page": page, "limit": limit}


@router.get("/{slug}")
async def get_gallery(slug: str, user=Depends(get_optional_user)):
    db = get_db()
    g = await db.galleries.find_one({"$or": [{"slug": slug}, {"_id": slug}]})
    if not g:
        raise HTTPException(404, "Galeria nao encontrada")
    is_owner = user and user["_id"] == g["photographer_id"]
    is_admin = user and user.get("role") == "admin"
    if g.get("status") != "published" and not is_owner and not is_admin:
        raise HTTPException(404, "Galeria nao encontrada")
    photos = []
    async for p in db.photos.find({"gallery_id": g["_id"]}).sort("created_at", 1):
        if p.get("status") != "approved" and not is_owner and not is_admin:
            continue
        item = serialize(p)
        item.pop("original_path", None)
        photos.append(item)
    photographer = await db.users.find_one({"_id": g["photographer_id"]})
    g["photographer"] = serialize(
        {
            "id": photographer["_id"],
            "name": photographer["name"],
            "slug": photographer.get("slug"),
            "avatar": photographer.get("avatar", ""),
            "bio": photographer.get("bio", ""),
            "city": photographer.get("city", ""),
            "rating": photographer.get("rating", 0),
            "review_count": photographer.get("review_count", 0),
        }
    ) if photographer else None
    data = serialize(g)
    data["photos"] = photos
    return data


@router.post("")
async def create_gallery(
    body: GalleryIn, user=Depends(require_role("photographer", "admin"))
):
    if user["role"] == "photographer" and not user.get("is_verified"):
        raise HTTPException(403, "Aguardando aprovacao do perfil de fotografo")
    db = get_db()
    gid = new_id()
    slug = await _unique_gallery_slug(body.title)
    doc = {
        "_id": gid,
        "photographer_id": user["_id"],
        "title": body.title.strip(),
        "slug": slug,
        "description": body.description,
        "sport": body.sport,
        "event_name": body.event_name,
        "team": body.team,
        "location": body.location,
        "event_date": _parse_date(body.event_date),
        "price": float(body.price),
        "status": "published",
        "views": 0,
        "created_at": now(),
    }
    await db.galleries.insert_one(doc)
    return serialize(doc)


@router.patch("/{gallery_id}")
async def update_gallery(
    gallery_id: str,
    body: GalleryIn,
    user=Depends(require_role("photographer", "admin")),
):
    db = get_db()
    g = await db.galleries.find_one({"_id": gallery_id})
    if not g:
        raise HTTPException(404, "Galeria nao encontrada")
    if user["role"] != "admin" and g["photographer_id"] != user["_id"]:
        raise HTTPException(403, "Acesso negado")
    updates = body.model_dump()
    updates["event_date"] = _parse_date(body.event_date)
    updates["updated_at"] = now()
    await db.galleries.update_one({"_id": gallery_id}, {"$set": updates})
    g.update(updates)
    return serialize(g)


@router.delete("/{gallery_id}")
async def delete_gallery(gallery_id: str, user=Depends(require_role("photographer", "admin"))):
    db = get_db()
    g = await db.galleries.find_one({"_id": gallery_id})
    if not g:
        raise HTTPException(404, "Galeria nao encontrada")
    if user["role"] != "admin" and g["photographer_id"] != user["_id"]:
        raise HTTPException(403, "Acesso negado")
    async for p in db.photos.find({"gallery_id": gallery_id}):
        storage.delete_photo_files(p["_id"])
        await db.face_embeddings.delete_many({"photo_id": p["_id"]})
        await db.favorites.delete_many({"photo_id": p["_id"]})
    await db.photos.delete_many({"gallery_id": gallery_id})
    await db.galleries.delete_one({"_id": gallery_id})
    return {"ok": True}
