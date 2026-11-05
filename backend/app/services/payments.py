from typing import Any

import mercadopago

from app.config import PHOTOGRAPHER_SHARE, PLATFORM_FEE
from app.database import get_db


async def get_mp_settings() -> dict:
    db = get_db()
    doc = await db.settings.find_one({"_id": "platform"}) or {}
    token = (doc.get("mp_access_token") or "").strip()
    public_key = (doc.get("mp_public_key") or "").strip()
    connected = bool(token) and not token.startswith("TEST-0000")
    return {
        "mp_access_token": token,
        "mp_public_key": public_key,
        "connected": connected,
        "mode": "live"
        if connected and not token.startswith("TEST-")
        else ("sandbox" if token.startswith("TEST-") and connected else "demo"),
        "collector_email": doc.get("mp_collector_email") or "",
        "webhook_url": doc.get("mp_webhook_url") or "",
        "updated_at": doc.get("updated_at"),
    }


def mask_token(token: str) -> str:
    if not token:
        return ""
    if len(token) <= 10:
        return "********"
    return token[:6] + "..." + token[-4:]


def split_amount(total: float) -> tuple[float, float]:
    photographer = round(float(total) * PHOTOGRAPHER_SHARE, 2)
    platform = round(float(total) - photographer, 2)
    return photographer, platform


def _mp_error(resp: dict) -> str:
    parts = []
    if resp.get("message"):
        parts.append(str(resp["message"]))
    if resp.get("error"):
        parts.append(str(resp["error"]))
    cause = resp.get("cause") or []
    if isinstance(cause, list):
        for item in cause[:3]:
            if isinstance(item, dict):
                parts.append(str(item.get("description") or item.get("code") or item))
            else:
                parts.append(str(item))
    text = " | ".join([p for p in parts if p]) or str(resp)[:240]
    return text


def create_preference(
    access_token: str,
    order_id: str,
    title: str,
    amount: float,
    payer_email: str,
    back_url: str,
    webhook_url: str = "",
    collector_email: str = "",
) -> dict[str, Any]:
    token = (access_token or "").strip()
    if not token or token.startswith("TEST-0000"):
        return {
            "id": f"demo-{order_id}",
            "init_point": f"{back_url}?status=approved&external_reference={order_id}&demo=1",
            "sandbox_init_point": f"{back_url}?status=approved&external_reference={order_id}&demo=1",
            "demo": True,
        }
    sdk = mercadopago.SDK(token)
    return_base = back_url.split("?")[0].rstrip("/")
    preference: dict[str, Any] = {
        "items": [
            {
                "id": order_id,
                "title": title[:120],
                "description": f"FotoArena pedido {order_id[:8]}",
                "quantity": 1,
                "currency_id": "BRL",
                "unit_price": round(float(amount), 2),
                "category_id": "art",
            }
        ],
        "external_reference": order_id,
        "statement_descriptor": "FOTOARENA",
        "binary_mode": False,
        "back_urls": {
            "success": return_base,
            "failure": return_base,
            "pending": return_base,
        },
        "auto_return": "approved",
        "payment_methods": {
            "installments": 12,
            "default_installments": 1,
        },
        "metadata": {
            "order_id": order_id,
            "platform_fee": PLATFORM_FEE,
        },
        "additional_info": {
            "items": [
                {
                    "id": order_id,
                    "title": title[:120],
                    "quantity": 1,
                    "unit_price": round(float(amount), 2),
                    "category_id": "art",
                }
            ]
        },
    }
    email = (payer_email or "").strip().lower()
    collector = (collector_email or "").strip().lower()
    if email and email != collector:
        preference["payer"] = {"email": email}
    if webhook_url:
        preference["notification_url"] = webhook_url.split("?")[0]
    result = sdk.preference().create(preference)
    resp = result.get("response") or {}
    if result.get("status") not in (200, 201) or not resp.get("id"):
        raise RuntimeError(f"Mercado Pago recusou a preferencia: {_mp_error(resp)}")
    init = resp.get("init_point") or resp.get("sandbox_init_point")
    if not init:
        raise RuntimeError("Mercado Pago nao devolveu o link de checkout")
    return {
        "id": resp.get("id"),
        "init_point": init,
        "sandbox_init_point": resp.get("sandbox_init_point"),
        "demo": False,
    }


def fetch_payment(access_token: str, payment_id: str) -> dict:
    sdk = mercadopago.SDK(access_token)
    result = sdk.payment().get(str(payment_id))
    return result.get("response") or {}


def fetch_merchant_order(access_token: str, order_id: str) -> dict:
    sdk = mercadopago.SDK(access_token)
    result = sdk.merchant_order().get(str(order_id))
    return result.get("response") or {}


def search_payment_by_reference(access_token: str, order_id: str) -> dict | None:
    sdk = mercadopago.SDK(access_token)
    result = sdk.payment().search(
        {
            "external_reference": order_id,
            "sort": "date_created",
            "criteria": "desc",
            "limit": 10,
        }
    )
    resp = result.get("response") or {}
    results = resp.get("results") or []
    return results[0] if results else None
