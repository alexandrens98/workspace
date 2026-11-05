from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app.auth import get_current_user, require_role
from app.config import PLATFORM_FEE
from app.database import get_db
from app.services.payments import (
    create_preference,
    fetch_merchant_order,
    fetch_payment,
    get_mp_settings,
    search_payment_by_reference,
    split_amount,
)
from app.utils import new_id, now, serialize

router = APIRouter(prefix="/api/orders", tags=["orders"])


class CheckoutIn(BaseModel):
    photo_ids: list[str] = Field(min_length=1)
    method: str = "mercadopago"


class ReviewIn(BaseModel):
    photographer_id: str
    rating: int = Field(ge=1, le=5)
    comment: str = ""


class ConfirmIn(BaseModel):
    payment_id: str | None = None
    collection_id: str | None = None





def _front_url(request: Request) -> str:
    origin = request.headers.get("origin") or ""
    if origin:
        return origin.rstrip("/")
    referer = request.headers.get("referer") or ""
    if referer:
        return referer.split("?", 1)[0].rsplit("/", 1)[0] if referer.count("/") >= 3 else referer.rstrip("/")
    return str(request.base_url).rstrip("/")


def _webhook_url(request: Request) -> str:
    origin = (request.headers.get("origin") or str(request.base_url)).rstrip("/")
    return f"{origin}/api/orders/webhook"


async def _create_pref(request: Request, order_id: str, title: str, amount: float, email: str):
    mp = await get_mp_settings()
    try:
        return create_preference(
            mp["mp_access_token"],
            order_id,
            title,
            amount,
            email,
            f"{_front_url(request)}/checkout/retorno",
            _webhook_url(request),
            mp.get("collector_email") or "",
        )
    except RuntimeError as exc:
        raise HTTPException(502, str(exc))


@router.post("/checkout")
async def checkout(
    body: CheckoutIn, request: Request, user=Depends(get_current_user)
):
    db = get_db()
    photos = []
    async for p in db.photos.find({"_id": {"$in": body.photo_ids}, "status": "approved"}):
        already = await db.order_items.find_one(
            {"buyer_id": user["_id"], "photo_id": p["_id"], "status": "paid"}
        )
        if already:
            continue
        photos.append(p)
    if not photos:
        raise HTTPException(400, "Nenhuma foto disponivel para compra")
    total = round(sum(float(p.get("price") or 19.9) for p in photos), 2)
    photographer_amount, platform_amount = split_amount(total)
    oid = new_id()
    order = {
        "_id": oid,
        "buyer_id": user["_id"],
        "type": "photos",
        "status": "pending",
        "total": total,
        "photographer_amount": photographer_amount,
        "platform_amount": platform_amount,
        "method": "mercadopago",
        "created_at": now(),
    }
    await db.orders.insert_one(order)
    for p in photos:
        ph, pl = split_amount(float(p.get("price") or 19.9))
        await db.order_items.insert_one(
            {
                "_id": new_id(),
                "order_id": oid,
                "buyer_id": user["_id"],
                "photo_id": p["_id"],
                "gallery_id": p["gallery_id"],
                "photographer_id": p["photographer_id"],
                "price": float(p.get("price") or 19.9),
                "photographer_amount": ph,
                "platform_amount": pl,
                "status": "pending",
                "payout_status": "pending",
                "created_at": now(),
            }
        )
    title = f"FotoArena - {len(photos)} foto(s)"
    pref = await _create_pref(request, oid, title, total, user["email"])
    await db.orders.update_one(
        {"_id": oid},
        {
            "$set": {
                "mp_preference_id": pref.get("id"),
                "demo": pref.get("demo", False),
                "platform_fee_pct": int(PLATFORM_FEE * 100),
            }
        },
    )
    return {
        "order_id": oid,
        "total": total,
        "init_point": pref.get("init_point"),
        "demo": pref.get("demo", False),
    }


@router.post("/confirm/{order_id}")
async def confirm_order(order_id: str, body: ConfirmIn | None = None, user=Depends(get_current_user)):
    db = get_db()
    order = await db.orders.find_one({"_id": order_id})
    if not order:
        raise HTTPException(404, "Pedido nao encontrado")
    if order["buyer_id"] != user["_id"] and user.get("role") != "admin":
        raise HTTPException(403, "Acesso negado")
    if order["status"] == "paid":
        return serialize(order)
    if order.get("demo"):
        await _mark_paid(order, source="demo")
        order["status"] = "paid"
        return serialize(order)
    mp = await get_mp_settings()
    if not mp["connected"]:
        raise HTTPException(400, "Pagamento ainda nao confirmado pelo Mercado Pago")
    body = body or ConfirmIn()
    payment_id = (body.payment_id or body.collection_id or "").strip()
    payment = None
    if payment_id and payment_id not in ("null", "None"):
        payment = fetch_payment(mp["mp_access_token"], payment_id)
    if not payment or not payment.get("id"):
        payment = search_payment_by_reference(mp["mp_access_token"], order_id)
    status = (payment or {}).get("status")
    if status in ("approved", "authorized"):
        await _mark_paid(order, source="mp_return", payment=payment)
        order = await db.orders.find_one({"_id": order_id})
        return serialize(order)
    raise HTTPException(400, f"Pagamento ainda nao aprovado ({status or 'ausente'})")


async def _mark_paid(order: dict, source: str = "manual", payment: dict | None = None):
    db = get_db()
    oid = order["_id"]
    extra = {"status": "paid", "paid_at": now(), "paid_source": source}
    if payment:
        extra["mp_payment_id"] = str(payment.get("id") or "")
        extra["mp_payment_status"] = payment.get("status")
        extra["mp_payment_type"] = payment.get("payment_type_id")
    await db.orders.update_one({"_id": oid}, {"$set": extra})
    await db.order_items.update_many(
        {"order_id": oid}, {"$set": {"status": "paid", "paid_at": now()}}
    )
    async for item in db.order_items.find({"order_id": oid}):
        await db.photos.update_one(
            {"_id": item["photo_id"]}, {"$inc": {"sales_count": 1}}
        )
        await db.users.update_one(
            {"_id": item["photographer_id"]}, {"$inc": {"sales_count": 1}}
        )


@router.get("/mine")
async def my_orders(user=Depends(get_current_user)):
    db = get_db()
    items = []
    async for o in db.orders.find({"buyer_id": user["_id"]}).sort("created_at", -1):
        photos = []
        async for it in db.order_items.find({"order_id": o["_id"]}):
            p = await db.photos.find_one({"_id": it["photo_id"]})
            if p:
                d = serialize(p)
                d.pop("original_path", None)
                d["item_status"] = it["status"]
                photos.append(d)
        o["photos"] = photos
        items.append(serialize(o))
    return {"items": items}


@router.get("/purchases")
async def my_purchases(user=Depends(get_current_user)):
    db = get_db()
    items = []
    async for it in db.order_items.find(
        {"buyer_id": user["_id"], "status": "paid"}
    ).sort("paid_at", -1):
        p = await db.photos.find_one({"_id": it["photo_id"]})
        if p:
            d = serialize(p)
            d.pop("original_path", None)
            d["purchased_at"] = it.get("paid_at")
            items.append(d)
    return {"items": items}


@router.get("/earnings")
async def earnings(user=Depends(require_role("photographer", "admin"))):
    db = get_db()
    pid = user["_id"]
    pipeline = [
        {"$match": {"photographer_id": pid, "status": "paid"}},
        {
            "$group": {
                "_id": None,
                "total": {"$sum": "$photographer_amount"},
                "sales": {"$sum": 1},
            }
        },
    ]
    agg = await db.order_items.aggregate(pipeline).to_list(1)
    total = agg[0]["total"] if agg else 0
    sales = agg[0]["sales"] if agg else 0
    recent = []
    async for it in db.order_items.find(
        {"photographer_id": pid, "status": "paid"}
    ).sort("paid_at", -1).limit(30):
        p = await db.photos.find_one({"_id": it["photo_id"]})
        it["thumb_url"] = p.get("thumb_url") if p else ""
        it["filename"] = p.get("filename") if p else ""
        recent.append(serialize(it))
    return {
        "total": round(float(total), 2),
        "sales": sales,
        "platform_fee_pct": 20,
        "recent": recent,
    }


@router.post("/reviews")
async def create_review(body: ReviewIn, user=Depends(get_current_user)):
    db = get_db()
    bought = await db.order_items.find_one(
        {"buyer_id": user["_id"], "photographer_id": body.photographer_id, "status": "paid"}
    )
    if not bought:
        raise HTTPException(403, "Compre uma foto deste fotografo para avaliar")
    existing = await db.reviews.find_one(
        {"buyer_id": user["_id"], "photographer_id": body.photographer_id}
    )
    if existing:
        raise HTTPException(409, "Voce ja avaliou este fotografo")
    doc = {
        "_id": new_id(),
        "buyer_id": user["_id"],
        "photographer_id": body.photographer_id,
        "rating": body.rating,
        "comment": body.comment.strip(),
        "created_at": now(),
    }
    await db.reviews.insert_one(doc)
    pipeline = [
        {"$match": {"photographer_id": body.photographer_id}},
        {"$group": {"_id": None, "avg": {"$avg": "$rating"}, "n": {"$sum": 1}}},
    ]
    agg = await db.reviews.aggregate(pipeline).to_list(1)
    if agg:
        await db.users.update_one(
            {"_id": body.photographer_id},
            {"$set": {"rating": round(agg[0]["avg"], 1), "review_count": agg[0]["n"]}},
        )
    return serialize(doc)


@router.post("/webhook")
@router.get("/webhook")
async def mp_webhook(request: Request):
    mp = await get_mp_settings()
    if not mp["connected"]:
        return {"ok": True, "ignored": True}
    payload = {}
    if request.method == "POST":
        try:
            payload = await request.json()
        except Exception:
            payload = {}
    topic = str(
        request.query_params.get("topic")
        or request.query_params.get("type")
        or payload.get("type")
        or payload.get("topic")
        or ""
    ).lower()
    data_id = (
        request.query_params.get("data.id")
        or request.query_params.get("id")
        or (payload.get("data") or {}).get("id")
        or payload.get("id")
    )
    payment = None
    order = None
    db = get_db()
    token = mp["mp_access_token"]
    if data_id:
        if "merchant" in topic:
            mo = fetch_merchant_order(token, str(data_id))
            ext = mo.get("external_reference")
            if ext:
                order = await db.orders.find_one({"_id": str(ext)})
            payments = mo.get("payments") or []
            approved = [p for p in payments if p.get("status") in ("approved", "authorized")]
            pid = (approved[0] if approved else (payments[0] if payments else {})).get("id")
            if pid:
                payment = fetch_payment(token, str(pid))
        else:
            payment = fetch_payment(token, str(data_id))
            ext = (payment or {}).get("external_reference")
            if ext:
                order = await db.orders.find_one({"_id": str(ext)})
    if not order:
        ext = payload.get("external_reference") or (payment or {}).get("external_reference")
        if ext:
            order = await db.orders.find_one({"_id": str(ext)})
    if order and order.get("status") != "paid":
        status = (payment or {}).get("status")
        if status in ("approved", "authorized") or order.get("demo"):
            await _mark_paid(order, source="webhook", payment=payment)
    return {"ok": True}
