import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BASE_DIR / "storage"
MODELS_DIR = BASE_DIR / "models"

for sub in ("originals", "previews", "avatars", "selfies"):
    (STORAGE_DIR / sub).mkdir(parents=True, exist_ok=True)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017")
MONGO_DB = os.getenv("MONGO_DB", "fotoarena")

JWT_SECRET = os.getenv("JWT_SECRET", "fotoarena-dev-secret-change-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = 60 * 24 * 7

OWNER_EMAIL = os.getenv("OWNER_EMAIL", "al92252935@gmail.com").lower()
OWNER_NAME = os.getenv("OWNER_NAME", "Administrador FotoArena")

MP_ACCESS_TOKEN = os.getenv("MP_ACCESS_TOKEN", "TEST-0000-fake-token")
MP_PUBLIC_KEY = os.getenv("MP_PUBLIC_KEY", "TEST-0000-fake-public")

PLATFORM_FEE = 0.20
PHOTOGRAPHER_SHARE = 0.80

FACE_MATCH_THRESHOLD = 0.45
