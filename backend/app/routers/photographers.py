from fastapi import APIRouter, HTTPException, Query

from app.database import get_db
from app.utils import serialize

router = APIRouter(prefix="/api/photographers", tags=["photographers"])


@router.get("")
async def list_photographers(
    q: str | None = None,
    sport: str | None = None,
    city: str | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(12, ge=1, le=48),
):
    db = get_db()
    filt: dict = {"role": "photographer", "is_active": True, "is_verified": True}
    if q:
        filt["$or"] = [
            {"name": {"$regex": q, "$options": "i"}},
            {"bio": {"$regex": q, "$options": "i"}},
            {"city": {"$regex": q, "$options": "i"}},
        ]
    if sport:
        filt["sport_focus"] = {"$regex": sport, "$options": "i"}
    if city:
        filt["city"] = {"$regex": city, "$options": "i"}
    total = await db.users.count_documents(filt)
    items = []
    cursor = (
        db.users.find(filt)
        .sort([("rating", -1), ("sales_count", -1)])
        .skip((page - 1) * limit)
        .limit(limit)
    )
    async for u in cursor:
        items.append(
            serialize(
                {
                    "id": u["_id"],
                    "name": u["name"],
                    "slug": u.get("slug"),
                    "avatar": u.get("avatar", ""),
                    "bio": u.get("bio", ""),
                    "city": u.get("city", ""),
                    "sport_focus": u.get("sport_focus", ""),
                    "rating": u.get("rating", 0),
                    "review_count": u.get("review_count", 0),
                    "sales_count": u.get("sales_count", 0),
                }
            )
        )
    return {"items": items, "total": total, "page": page}


@router.get("/{slug}")
async def photographer_profile(slug: str):
    db = get_db()
    u = await db.users.find_one(
        {
            "$or": [{"slug": slug}, {"_id": slug}],
            "role": "photographer",
            "is_active": True,
        }
    )
    if not u:
        raise HTTPException(404, "Fotografo nao encontrado")
    galleries = []
    async for g in db.galleries.find(
        {"photographer_id": u["_id"], "status": "published"}
    ).sort("event_date", -1):
        cover = await db.photos.find_one(
            {"gallery_id": g["_id"], "status": "approved"}, sort=[("created_at", 1)]
        )
        g["cover_url"] = cover["thumb_url"] if cover else ""
        g["photo_count"] = await db.photos.count_documents(
            {"gallery_id": g["_id"], "status": "approved"}
        )
        galleries.append(serialize(g))
    reviews = []
    async for r in db.reviews.find({"photographer_id": u["_id"]}).sort("created_at", -1).limit(20):
        buyer = await db.users.find_one({"_id": r["buyer_id"]})
        r["buyer_name"] = buyer["name"] if buyer else "Comprador"
        r["buyer_avatar"] = buyer.get("avatar", "") if buyer else ""
        reviews.append(serialize(r))
    profile = serialize(
        {
            "id": u["_id"],
            "name": u["name"],
            "slug": u.get("slug"),
            "avatar": u.get("avatar", ""),
            "bio": u.get("bio", ""),
            "city": u.get("city", ""),
            "sport_focus": u.get("sport_focus", ""),
            "instagram": u.get("instagram", ""),
            "website": u.get("website", ""),
            "is_verified": u.get("is_verified", False),
            "rating": u.get("rating", 0),
            "review_count": u.get("review_count", 0),
            "sales_count": u.get("sales_count", 0),
            "created_at": u.get("created_at"),
        }
    )
    profile["galleries"] = galleries
    profile["reviews"] = reviews
    return profile
