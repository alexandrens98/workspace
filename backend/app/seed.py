import io
import math
import random
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from app.config import OWNER_EMAIL, OWNER_NAME
from app.database import get_db
from app.services import face, storage
from app.utils import new_id, now, slugify

DEMO_EMAILS = {
    "xena.w@example.org",
    "lucas@fotoarena.com",
    "marina@fotoarena.com",
    "rafael@fotoarena.com",
    "juliana@fotoarena.com",
    "pedro@fotoarena.com",
    "camila@fotoarena.com",
}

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
    "Surf",
]

PALETTES = [
    ((18, 48, 92), (34, 139, 87), (245, 196, 72)),
    ((20, 20, 20), (220, 50, 47), (250, 250, 250)),
    ((12, 74, 110), (238, 155, 0), (20, 30, 48)),
    ((40, 12, 60), (255, 90, 31), (180, 220, 255)),
    ((8, 61, 40), (232, 232, 232), (200, 40, 40)),
    ((15, 32, 68), (0, 168, 150), (255, 209, 102)),
]


def _font(size: int):
    for p in (
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _gradient(w, h, c1, c2):
    img = Image.new("RGB", (w, h), c1)
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(h - 1, 1)
        r = int(c1[0] + (c2[0] - c1[0]) * t)
        g = int(c1[1] + (c2[1] - c1[1]) * t)
        b = int(c1[2] + (c2[2] - c1[2]) * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))
    return img


def _draw_athlete(draw, cx, cy, scale, jersey, skin=(224, 180, 140)):
    s = scale
    draw.ellipse([cx - 18 * s, cy - 78 * s, cx + 18 * s, cy - 42 * s], fill=skin)
    draw.ellipse([cx - 14 * s, cy - 74 * s, cx + 14 * s, cy - 50 * s], fill=(40, 28, 20))
    draw.rounded_rectangle(
        [cx - 22 * s, cy - 40 * s, cx + 22 * s, cy + 10 * s], radius=8, fill=jersey
    )
    draw.rectangle([cx - 20 * s, cy + 8 * s, cx - 4 * s, cy + 55 * s], fill=(30, 30, 40))
    draw.rectangle([cx + 4 * s, cy + 8 * s, cx + 20 * s, cy + 55 * s], fill=(30, 30, 40))
    draw.rectangle([cx - 38 * s, cy - 32 * s, cx - 22 * s, cy + 8 * s], fill=jersey)
    draw.rectangle([cx + 22 * s, cy - 32 * s, cx + 38 * s, cy + 8 * s], fill=jersey)


def make_sport_image(sport: str, title: str, w=1600, h=1066, seed=1) -> bytes:
    rng = random.Random(seed)
    c1, c2, accent = PALETTES[seed % len(PALETTES)]
    img = _gradient(w, h, c1, c2)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    for i in range(18):
        x = rng.randint(-50, w)
        y = rng.randint(-50, h)
        r = rng.randint(40, 220)
        d.ellipse([x, y, x + r, y + r], fill=(*accent, rng.randint(18, 50)))
    for i in range(6):
        _draw_athlete(
            d,
            rng.randint(180, w - 180),
            rng.randint(420, h - 160),
            rng.uniform(1.6, 2.8),
            accent,
        )
    if sport in ("Futebol", "Futsal"):
        bx, by = rng.randint(200, w - 200), rng.randint(200, h - 200)
        d.ellipse([bx, by, bx + 54, by + 54], fill=(245, 245, 245, 230))
        d.ellipse([bx + 8, by + 8, bx + 46, by + 46], outline=(20, 20, 20, 200), width=3)
    composed = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    composed = composed.filter(ImageFilter.GaussianBlur(radius=0.4))
    draw = ImageDraw.Draw(composed)
    draw.rectangle([0, h - 160, w, h], fill=(8, 10, 16))
    draw.text((48, 40), sport.upper(), font=_font(36), fill=accent)
    draw.text((48, h - 130), title, font=_font(42), fill=(255, 255, 255))
    draw.text((48, h - 70), "FotoArena  ·  cobertura profissional", font=_font(22), fill=(180, 190, 200))
    buf = io.BytesIO()
    composed.save(buf, "JPEG", quality=88)
    return buf.getvalue()


def make_portrait(seed=1, name="Atleta") -> bytes:
    rng = random.Random(seed)
    w, h = 900, 900
    bg = (rng.randint(20, 60), rng.randint(20, 60), rng.randint(30, 80))
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    skin = (rng.randint(160, 230), rng.randint(120, 180), rng.randint(90, 140))
    d.ellipse([250, 160, 650, 560], fill=skin)
    d.ellipse([310, 280, 390, 360], fill=(30, 30, 30))
    d.ellipse([510, 280, 590, 360], fill=(30, 30, 30))
    d.arc([360, 380, 540, 500], 10, 170, fill=(120, 60, 60), width=6)
    d.rectangle([280, 560, 620, 900], fill=(rng.randint(10, 80), rng.randint(40, 140), rng.randint(80, 180)))
    d.text((40, 40), name, font=_font(28), fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90)
    return buf.getvalue()


PHOTOGRAPHERS = [
    {
        "name": "Marina Alves",
        "email": "marina@fotoarena.com",
        "city": "Sao Paulo",
        "sport_focus": "Futebol",
        "bio": "Cobertura de futebol amador e profissional ha 12 anos. Luz natural e emocao no detalhe.",
        "instagram": "@marina.alves.foto",
    },
    {
        "name": "Rafael Costa",
        "email": "rafael@fotoarena.com",
        "city": "Rio de Janeiro",
        "sport_focus": "Surf",
        "bio": "Especialista em esportes de acao e praia. Linha de agua, spray e por do sol.",
        "instagram": "@rafaelcosta.action",
    },
    {
        "name": "Juliana Mendes",
        "email": "juliana@fotoarena.com",
        "city": "Belo Horizonte",
        "sport_focus": "Volei",
        "bio": "Volei indoor e de praia. Momento do ataque, defesa e celebracao.",
        "instagram": "@jumendes.sports",
    },
    {
        "name": "Pedro Nogueira",
        "email": "pedro@fotoarena.com",
        "city": "Curitiba",
        "sport_focus": "Corrida",
        "bio": "Maratonas, trails e provas de rua. Registro de superacao quilometro a quilometro.",
        "instagram": "@pedro.nogueira",
    },
]

GALLERIES = [
    ("Final Copa Ouro Sub-17", "Futebol", "Copa Ouro", "Estrelas FC", "Arena Pacaembu, SP", 8, 24.9),
    ("Campeonato Carioca de Surf", "Surf", "Carioca Surf Pro", "Selecao RJ", "Praia da Barra, RJ", 10, 29.9),
    ("Superliga Feminina - Quartas", "Volei", "Superliga", "Minas Tenis", "Mineirinho, BH", 7, 19.9),
    ("Maratona de Curitiba 2026", "Corrida", "Maratona CWB", "Pelotao Verde", "Parque Barigui, PR", 9, 14.9),
    ("Liga Futsal Interior", "Futsal", "Liga Interior", "Gremio Futsal", "Ginasio Municipal, SP", 6, 16.9),
    ("Open de Tenis do Ibirapuera", "Tenis", "Open Ibirapuera", "Clube Paulista", "Ibirapuera, SP", 5, 22.9),
    ("Night Run 10K", "Corrida", "Night Run", "Team Neon", "Marginal Pinheiros, SP", 6, 12.9),
    ("Copa Basquete Universitaria", "Basquete", "CUA 2026", "USP Tigers", "Ginásio da USP, SP", 7, 18.9),
]


async def ensure_owner_admin():
    db = get_db()
    owner = await db.users.find_one({"email": OWNER_EMAIL})
    if owner:
        updates = {"role": "admin", "is_active": True, "is_verified": True}
        if not owner.get("password_hash"):
            updates["must_set_password"] = True
        await db.users.update_one({"_id": owner["_id"]}, {"$set": updates})
    else:
        await db.users.insert_one(
            {
                "_id": new_id(),
                "name": OWNER_NAME,
                "email": OWNER_EMAIL,
                "password_hash": None,
                "must_set_password": True,
                "role": "admin",
                "slug": slugify(OWNER_NAME),
                "city": "",
                "sport_focus": "",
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
        )
    await db.users.update_many(
        {"email": {"$in": list(DEMO_EMAILS)}},
        {"$set": {"password_hash": None, "must_set_password": False, "is_active": False}},
    )


async def clear_demo_marketplace():
    db = get_db()
    settings = await db.settings.find_one({"_id": "platform"}) or {}
    if settings.get("demo_marketplace_cleared"):
        return
    async for p in db.photos.find({}):
        storage.delete_photo_files(p["_id"])
    await db.photos.delete_many({})
    await db.galleries.delete_many({})
    await db.face_embeddings.delete_many({})
    await db.favorites.delete_many({})
    await db.settings.update_one(
        {"_id": "platform"},
        {"$set": {"demo_marketplace_cleared": True, "updated_at": now()}},
        upsert=True,
    )


async def seed_if_empty():
    await ensure_owner_admin()
    await clear_demo_marketplace()
    return

    buyer_id = new_id()

    photographer_ids = []
    for i, p in enumerate(PHOTOGRAPHERS):
        uid = new_id()
        avatar_bytes = make_portrait(seed=20 + i, name=p["name"])
        avatar_url = storage.save_avatar(uid, avatar_bytes)
        await db.users.insert_one(
            {
                "_id": uid,
                "name": p["name"],
                "email": p["email"],
                "password_hash": None,
                "role": "photographer",
                "slug": slugify(p["name"]),
                "city": p["city"],
                "sport_focus": p["sport_focus"],
                "bio": p["bio"],
                "instagram": p["instagram"],
                "website": "",
                "avatar": avatar_url,
                "is_active": True,
                "is_verified": True,
                "rating": round(4.4 + i * 0.15, 1),
                "review_count": 8 + i * 3,
                "sales_count": 40 + i * 17,
                "created_at": now(),
                "auth_provider": "email",
            }
        )
        photographer_ids.append(uid)

    pending_id = new_id()
    await db.users.insert_one(
        {
            "_id": pending_id,
            "name": "Camila Rocha",
            "email": "camila@fotoarena.com",
            "password_hash": None,
            "role": "photographer",
            "slug": "camila-rocha",
            "city": "Porto Alegre",
            "sport_focus": "Ciclismo",
            "bio": "Aguardando aprovacao para vender galerias de ciclismo.",
            "instagram": "@camila.rocha",
            "website": "",
            "avatar": "",
            "is_active": True,
            "is_verified": False,
            "rating": 0,
            "review_count": 0,
            "sales_count": 0,
            "created_at": now(),
            "auth_provider": "email",
        }
    )

    for gi, g in enumerate(GALLERIES):
        title, sport, event, team, location, n_photos, price = g
        photographer_id = photographer_ids[gi % len(photographer_ids)]
        gid = new_id()
        event_date = datetime.now(timezone.utc) - timedelta(days=5 + gi * 9)
        await db.galleries.insert_one(
            {
                "_id": gid,
                "photographer_id": photographer_id,
                "title": title,
                "slug": slugify(title),
                "description": f"Cobertura completa de {event}. {n_photos} fotos profissionais prontas para download.",
                "sport": sport,
                "event_name": event,
                "team": team,
                "location": location,
                "event_date": event_date,
                "price": price,
                "status": "published",
                "views": 120 + gi * 40,
                "created_at": now(),
            }
        )
        for pi in range(n_photos):
            pid = new_id()
            data = make_sport_image(sport, f"{title} #{pi + 1}", seed=gi * 20 + pi)
            original = storage.save_original(pid, data, "jpg")
            preview_url, thumb_url, w, h = storage.make_preview(pid, data)
            embeddings = []
            try:
                embeddings = face.extract_embeddings(data)
            except Exception:
                embeddings = []
            await db.photos.insert_one(
                {
                    "_id": pid,
                    "gallery_id": gid,
                    "photographer_id": photographer_id,
                    "filename": f"{slugify(title)}-{pi + 1}.jpg",
                    "original_path": original,
                    "preview_url": preview_url,
                    "thumb_url": thumb_url,
                    "width": w,
                    "height": h,
                    "price": price,
                    "status": "approved",
                    "has_faces": len(embeddings) > 0,
                    "sales_count": 1 if pi == 0 and gi == 0 else 0,
                    "created_at": now(),
                }
            )
            if embeddings:
                await db.face_embeddings.insert_one(
                    {
                        "_id": new_id(),
                        "photo_id": pid,
                        "gallery_id": gid,
                        "vectors": embeddings,
                        "created_at": now(),
                    }
                )

        if gi == 0:
            first_photo = await db.photos.find_one({"gallery_id": gid})
            if first_photo:
                oid = new_id()
                await db.orders.insert_one(
                    {
                        "_id": oid,
                        "buyer_id": buyer_id,
                        "type": "photos",
                        "status": "paid",
                        "total": price,
                        "photographer_amount": round(price * 0.8, 2),
                        "platform_amount": round(price * 0.2, 2),
                        "method": "mercadopago",
                        "created_at": now(),
                        "paid_at": now(),
                    }
                )
                await db.order_items.insert_one(
                    {
                        "_id": new_id(),
                        "order_id": oid,
                        "buyer_id": buyer_id,
                        "photo_id": first_photo["_id"],
                        "gallery_id": gid,
                        "photographer_id": photographer_id,
                        "price": price,
                        "photographer_amount": round(price * 0.8, 2),
                        "platform_amount": round(price * 0.2, 2),
                        "status": "paid",
                        "created_at": now(),
                        "paid_at": now(),
                    }
                )
                await db.reviews.insert_one(
                    {
                        "_id": new_id(),
                        "buyer_id": buyer_id,
                        "photographer_id": photographer_id,
                        "rating": 5,
                        "comment": "Fotos nítidas e entrega rápida. Meu filho amou o lance do gol.",
                        "created_at": now(),
                    }
                )
