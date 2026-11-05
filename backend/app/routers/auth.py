from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import BaseModel, EmailStr, Field

from app.auth import (
    create_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.config import OWNER_EMAIL
from app.database import get_db
from app.services.storage import save_avatar
from app.utils import new_id, now, serialize, slugify

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=6, max_length=72)
    role: str = Field(pattern="^(photographer|buyer)$")
    city: str | None = None
    sport_focus: str | None = None


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class ProfileIn(BaseModel):
    name: str | None = None
    bio: str | None = None
    city: str | None = None
    sport_focus: str | None = None
    instagram: str | None = None
    website: str | None = None
    pix_key: str | None = None


class SetupPasswordIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=72)
    name: str | None = Field(default=None, min_length=2, max_length=80)


async def _unique_slug(base: str) -> str:
    db = get_db()
    slug = slugify(base)
    n = 0
    while await db.users.find_one({"slug": slug}):
        n += 1
        slug = f"{slugify(base)}-{n}"
    return slug


def _public_user(user: dict) -> dict:
    data = serialize(user)
    data.pop("password_hash", None)
    data.pop("google_sub", None)
    return data


@router.post("/register")
async def register(body: RegisterIn):
    db = get_db()
    existing = await db.users.find_one({"email": body.email.lower()})
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email ja cadastrado")
    if body.email.lower() == OWNER_EMAIL:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Use Definir senha para a conta admin")
    uid = new_id()
    slug = await _unique_slug(body.name)
    user = {
        "_id": uid,
        "name": body.name.strip(),
        "email": body.email.lower(),
        "password_hash": hash_password(body.password),
        "role": body.role,
        "slug": slug,
        "city": body.city or "",
        "sport_focus": body.sport_focus or "",
        "bio": "",
        "instagram": "",
        "website": "",
        "avatar": "",
        "is_active": True,
        "is_verified": body.role == "buyer",
        "rating": 0,
        "review_count": 0,
        "sales_count": 0,
        "created_at": now(),
        "auth_provider": "email",
    }
    await db.users.insert_one(user)
    token = create_token(uid, body.role)
    return {"token": token, "user": _public_user(user)}


@router.post("/login")
async def login(body: LoginIn):
    db = get_db()
    user = await db.users.find_one({"email": body.email.lower()})
    if user and user.get("must_set_password") and not user.get("password_hash"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Defina sua senha em /definir-senha")
    if not user or not user.get("password_hash"):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciais invalidas")
    if not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciais invalidas")
    if not user.get("is_active", True):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Conta desativada")
    token = create_token(user["_id"], user["role"])
    return {"token": token, "user": _public_user(user)}


@router.get("/setup-status")
async def setup_status(email: str):
    db = get_db()
    user = await db.users.find_one({"email": email.lower()})
    needs = bool(user and user.get("must_set_password") and not user.get("password_hash"))
    return {"needs_setup": needs, "email": email.lower() if needs else None}


@router.post("/setup-password")
async def setup_password(body: SetupPasswordIn):
    db = get_db()
    email = body.email.lower()
    user = await db.users.find_one({"email": email})
    allowed = user and (
        (user.get("must_set_password") and not user.get("password_hash"))
        or (email == OWNER_EMAIL and not user.get("password_hash"))
    )
    if not allowed:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Esta conta nao precisa definir senha")
    updates = {
        "password_hash": hash_password(body.password),
        "must_set_password": False,
        "is_active": True,
        "is_verified": True,
        "role": "admin" if email == OWNER_EMAIL else user.get("role"),
        "updated_at": now(),
    }
    if body.name:
        updates["name"] = body.name.strip()
    await db.users.update_one({"_id": user["_id"]}, {"$set": updates})
    user.update(updates)
    token = create_token(user["_id"], user["role"])
    return {"token": token, "user": _public_user(user)}


@router.get("/me")
async def me(user=Depends(get_current_user)):
    return _public_user(user)


@router.patch("/me")
async def update_me(body: ProfileIn, user=Depends(get_current_user)):
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if updates:
        updates["updated_at"] = now()
        await get_db().users.update_one({"_id": user["_id"]}, {"$set": updates})
        user.update(updates)
    return _public_user(user)


@router.post("/me/avatar")
async def upload_avatar(
    file: UploadFile = File(...),
    user=Depends(get_current_user),
):
    data = await file.read()
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(400, "Arquivo muito grande")
    url = save_avatar(user["_id"], data)
    await get_db().users.update_one({"_id": user["_id"]}, {"$set": {"avatar": url}})
    return {"avatar": url}
