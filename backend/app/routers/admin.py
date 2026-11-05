from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, EmailStr, Field

from app.auth import hash_password, require_role
from app.config import OWNER_EMAIL, PLATFORM_FEE
from app.database import get_db
from app.services import storage
from app.services.payments import get_mp_settings, mask_token
from app.utils import new_id, now, serialize, slugify

router = APIRouter(prefix="/api/admin", tags=["admin"])
admin_dep = require_role("admin")


class StatusIn(BaseModel):
    is_active: bool | None = None
    is_verified: bool | None = None
    role: str | None = None


class PhotoStatusIn(BaseModel):
    status: str


class MercadoPagoIn(BaseModel):
    mp_access_token: str | None = None
    mp_public_key: str | None = None
    mp_collector_email: str | None = None


class PayoutIn(BaseModel):
    photographer_id: str
    amount: float
    note: str = ""


class PhotographerCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=6, max_length=72)
    city: str = ""
    sport_focus: str = ""


class FinanceUpdateIn(BaseModel):
    status: str | None = None
    total: float | None = None
    photographer_amount: float | None = None
    platform_amount: float | None = None


@router.get("/stats")
async def stats(_=Depends(admin_dep)):
    db = get_db()
    users = await db.users.count_documents({})
    photographers = await db.users.count_documents({"role": "photographer"})
    pending = await db.users.count_documents(
        {"role": "photographer", "is_verified": False}
    )
    photos = await db.photos.count_documents({})
    galleries = await db.galleries.count_documents({})
    paid = await db.orders.count_documents({"status": "paid"})
    pipeline = [
        {"$match": {"status": "paid"}},
        {
            "$group": {
                "_id": None,
                "gmv": {"$sum": "$total"},
                "platform": {"$sum": {"$ifNull": ["$platform_amount", 0]}},
            }
        },
    ]
    agg = await db.orders.aggregate(pipeline).to_list(1)
    gmv = agg[0]["gmv"] if agg else 0
    platform = agg[0]["platform"] if agg else 0
    due_pipe = [
        {"$match": {"status": "paid", "payout_status": {"$ne": "paid"}}},
        {"$group": {"_id": None, "due": {"$sum": "$photographer_amount"}}},
    ]
    due_agg = await db.order_items.aggregate(due_pipe).to_list(1)
    photographer_due = due_agg[0]["due"] if due_agg else 0
    mp = await get_mp_settings()
    return {
        "users": users,
        "photographers": photographers,
        "pending_photographers": pending,
        "photos": photos,
        "galleries": galleries,
        "paid_orders": paid,
        "gmv": round(float(gmv), 2),
        "platform_revenue": round(float(platform), 2),
        "photographer_due": round(float(photographer_due), 2),
        "platform_fee_pct": int(PLATFORM_FEE * 100),
        "mp_connected": mp["connected"],
        "mp_mode": mp["mode"],
    }


@router.get("/users")
async def list_users(
    role: str | None = None,
    q: str | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    _=Depends(admin_dep),
):
    db = get_db()
    filt: dict = {}
    if role:
        filt["role"] = role
    if q:
        filt["$or"] = [
            {"name": {"$regex": q, "$options": "i"}},
            {"email": {"$regex": q, "$options": "i"}},
        ]
    total = await db.users.count_documents(filt)
    items = []
    cursor = db.users.find(filt).sort("created_at", -1).skip((page - 1) * limit).limit(limit)
    async for u in cursor:
        items.append(serialize(u))
    return {"items": items, "total": total}


@router.patch("/users/{user_id}")
async def update_user(user_id: str, body: StatusIn, _=Depends(admin_dep)):
    db = get_db()
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(400, "Nada para atualizar")
    result = await db.users.update_one({"_id": user_id}, {"$set": updates})
    if result.matched_count == 0:
        raise HTTPException(404, "Usuario nao encontrado")
    user = await db.users.find_one({"_id": user_id})
    return serialize(user)


@router.post("/photographers")
async def create_photographer(body: PhotographerCreateIn, _=Depends(admin_dep)):
    db = get_db()
    email = body.email.lower()
    if await db.users.find_one({"email": email}):
        raise HTTPException(409, "Email ja cadastrado")
    uid = new_id()
    slug = slugify(body.name)
    n = 0
    while await db.users.find_one({"slug": slug}):
        n += 1
        slug = f"{slugify(body.name)}-{n}"
    user = {
        "_id": uid,
        "name": body.name.strip(),
        "email": email,
        "password_hash": hash_password(body.password),
        "role": "photographer",
        "slug": slug,
        "city": body.city,
        "sport_focus": body.sport_focus,
        "bio": "",
        "instagram": "",
        "website": "",
        "avatar": "",
        "is_active": True,
        "is_verified": True,
        "rating": 0,
        "review_count": 0,
        "sales_count": 0,
        "created_at": now(),
        "auth_provider": "email",
    }
    await db.users.insert_one(user)
    return serialize(user)


@router.delete("/users/{user_id}")
async def delete_user(user_id: str, admin=Depends(admin_dep)):
    db = get_db()
    user = await db.users.find_one({"_id": user_id})
    if not user:
        raise HTTPException(404, "Usuario nao encontrado")
    if user.get("email") == OWNER_EMAIL or user["_id"] == admin["_id"]:
        raise HTTPException(400, "Nao e possivel excluir a conta admin principal")
    if user.get("role") == "photographer":
        async for g in db.galleries.find({"photographer_id": user_id}):
            async for p in db.photos.find({"gallery_id": g["_id"]}):
                storage.delete_photo_files(p["_id"])
                await db.face_embeddings.delete_many({"photo_id": p["_id"]})
                await db.favorites.delete_many({"photo_id": p["_id"]})
            await db.photos.delete_many({"gallery_id": g["_id"]})
        await db.galleries.delete_many({"photographer_id": user_id})
        await db.reviews.delete_many({"photographer_id": user_id})
    await db.users.delete_one({"_id": user_id})
    return {"ok": True}


@router.delete("/photos/{photo_id}")
async def admin_delete_photo(photo_id: str, _=Depends(admin_dep)):
    db = get_db()
    p = await db.photos.find_one({"_id": photo_id})
    if not p:
        raise HTTPException(404, "Foto nao encontrada")
    await db.photos.delete_one({"_id": photo_id})
    await db.face_embeddings.delete_many({"photo_id": photo_id})
    await db.favorites.delete_many({"photo_id": photo_id})
    storage.delete_photo_files(photo_id)
    return {"ok": True}


@router.get("/photos")
async def list_photos(
    status: str | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(24, ge=1, le=100),
    _=Depends(admin_dep),
):
    db = get_db()
    filt = {}
    if status:
        filt["status"] = status
    total = await db.photos.count_documents(filt)
    items = []
    cursor = db.photos.find(filt).sort("created_at", -1).skip((page - 1) * limit).limit(limit)
    async for p in cursor:
        d = serialize(p)
        d.pop("original_path", None)
        items.append(d)
    return {"items": items, "total": total}


@router.patch("/photos/{photo_id}")
async def update_photo(photo_id: str, body: PhotoStatusIn, _=Depends(admin_dep)):
    db = get_db()
    result = await db.photos.update_one(
        {"_id": photo_id}, {"$set": {"status": body.status}}
    )
    if result.matched_count == 0:
        raise HTTPException(404, "Foto nao encontrada")
    return {"ok": True}


@router.get("/finance")
async def finance(_=Depends(admin_dep)):
    db = get_db()
    items = []
    async for o in db.orders.find({}).sort("created_at", -1).limit(100):
        buyer = await db.users.find_one({"_id": o["buyer_id"]})
        o["buyer_name"] = buyer["name"] if buyer else ""
        o["buyer_email"] = buyer["email"] if buyer else ""
        items.append(serialize(o))
    return {"items": items}


@router.patch("/finance/{order_id}")
async def update_finance(order_id: str, body: FinanceUpdateIn, _=Depends(admin_dep)):
    db = get_db()
    order = await db.orders.find_one({"_id": order_id})
    if not order:
        raise HTTPException(404, "Pedido nao encontrado")
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(400, "Nada para atualizar")
    if "status" in updates and updates["status"] not in ("pending", "paid", "cancelled"):
        raise HTTPException(400, "Status invalido")
    if "total" in updates:
        updates["total"] = round(float(updates["total"]), 2)
    if "photographer_amount" in updates:
        updates["photographer_amount"] = round(float(updates["photographer_amount"]), 2)
    if "platform_amount" in updates:
        updates["platform_amount"] = round(float(updates["platform_amount"]), 2)
    updates["updated_at"] = now()
    await db.orders.update_one({"_id": order_id}, {"$set": updates})
    if "status" in updates:
        item_set = {"status": updates["status"]}
        if updates["status"] == "paid":
            item_set["paid_at"] = now()
        await db.order_items.update_many({"order_id": order_id}, {"$set": item_set})
    order = await db.orders.find_one({"_id": order_id})
    return serialize(order)


@router.delete("/finance/{order_id}")
async def delete_finance(order_id: str, _=Depends(admin_dep)):
    db = get_db()
    order = await db.orders.find_one({"_id": order_id})
    if not order:
        raise HTTPException(404, "Pedido nao encontrado")
    await db.order_items.delete_many({"order_id": order_id})
    await db.orders.delete_one({"_id": order_id})
    return {"ok": True}


@router.get("/mercadopago")
async def mp_status(request: Request, _=Depends(admin_dep)):
    mp = await get_mp_settings()
    origin = (request.headers.get("origin") or str(request.base_url)).rstrip("/")
    return {
        "connected": mp["connected"],
        "mode": mp["mode"],
        "mp_access_token_masked": mask_token(mp["mp_access_token"]),
        "mp_public_key": mp["mp_public_key"],
        "mp_collector_email": mp["collector_email"],
        "webhook_url": f"{origin}/api/orders/webhook",
        "platform_fee_pct": int(PLATFORM_FEE * 100),
        "updated_at": mp["updated_at"].isoformat() if mp.get("updated_at") else None,
    }


@router.post("/mercadopago")
async def save_mp(body: MercadoPagoIn, request: Request, _=Depends(admin_dep)):
    db = get_db()
    current = await db.settings.find_one({"_id": "platform"}) or {}
    token = (body.mp_access_token or "").strip()
    if token in ("", "********") or token.endswith("..."):
        token = current.get("mp_access_token") or ""
    origin = (request.headers.get("origin") or str(request.base_url)).rstrip("/")
    webhook = f"{origin}/api/orders/webhook"
    updates = {
        "mp_access_token": token,
        "mp_public_key": (body.mp_public_key or current.get("mp_public_key") or "").strip(),
        "mp_collector_email": (body.mp_collector_email or current.get("mp_collector_email") or "").strip(),
        "mp_webhook_url": webhook,
        "updated_at": now(),
    }
    await db.settings.update_one({"_id": "platform"}, {"$set": updates}, upsert=True)
    mp = await get_mp_settings()
    return {
        "ok": True,
        "connected": mp["connected"],
        "mode": mp["mode"],
        "mp_access_token_masked": mask_token(mp["mp_access_token"]),
        "mp_public_key": mp["mp_public_key"],
        "mp_collector_email": mp["collector_email"],
        "webhook_url": webhook,
        "platform_fee_pct": int(PLATFORM_FEE * 100),
    }


@router.get("/payouts")
async def payouts(_=Depends(admin_dep)):
    db = get_db()
    pipeline = [
        {"$match": {"status": "paid"}},
        {
            "$group": {
                "_id": "$photographer_id",
                "earned": {"$sum": "$photographer_amount"},
                "commission": {"$sum": "$platform_amount"},
                "sales": {"$sum": 1},
                "pending": {
                    "$sum": {
                        "$cond": [
                            {"$ne": [{"$ifNull": ["$payout_status", "pending"]}, "paid"]},
                            "$photographer_amount",
                            0,
                        ]
                    }
                },
            }
        },
    ]
    rows = []
    async for row in db.order_items.aggregate(pipeline):
        u = await db.users.find_one({"_id": row["_id"]})
        rows.append(
            {
                "photographer_id": row["_id"],
                "name": u["name"] if u else "Fotografo",
                "email": u["email"] if u else "",
                "pix_key": (u or {}).get("pix_key") or "",
                "earned": round(float(row["earned"]), 2),
                "commission": round(float(row["commission"]), 2),
                "pending": round(float(row["pending"]), 2),
                "sales": row["sales"],
            }
        )
    rows.sort(key=lambda x: x["pending"], reverse=True)
    return {"items": rows, "platform_fee_pct": int(PLATFORM_FEE * 100)}


@router.post("/payouts")
async def mark_payout(body: PayoutIn, user=Depends(admin_dep)):
    db = get_db()
    pending_items = []
    total = 0.0
    async for it in db.order_items.find(
        {
            "photographer_id": body.photographer_id,
            "status": "paid",
            "payout_status": {"$ne": "paid"},
        }
    ):
        pending_items.append(it["_id"])
        total += float(it.get("photographer_amount") or 0)
    amount = round(float(body.amount or total), 2)
    if amount <= 0 or not pending_items:
        raise HTTPException(400, "Nada a pagar para este fotografo")
    await db.order_items.update_many(
        {"_id": {"$in": pending_items}},
        {"$set": {"payout_status": "paid", "payout_at": now()}},
    )
    doc = {
        "_id": new_id(),
        "photographer_id": body.photographer_id,
        "amount": amount,
        "note": body.note,
        "admin_id": user["_id"],
        "created_at": now(),
    }
    await db.payouts.insert_one(doc)
    return serialize(doc)
