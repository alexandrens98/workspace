import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.config import STORAGE_DIR
from app.database import connect, disconnect
from app.routers import admin, auth, face_search, galleries, media, orders, photographers, photos
from app.seed import seed_if_empty


@asynccontextmanager
async def lifespan(_: FastAPI):
    await connect()
    await seed_if_empty()
    yield
    await disconnect()


app = FastAPI(title="FotoArena API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(galleries.router)
app.include_router(photos.router)
app.include_router(photographers.router)
app.include_router(orders.router)
app.include_router(face_search.router)
app.include_router(admin.router)
app.include_router(media.router)

STORAGE_DIR.mkdir(parents=True, exist_ok=True)


@app.get("/api/health")
async def health():
    return {"ok": True, "name": "FotoArena"}


FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", "/app/frontend/dist"))


@app.get("/{full_path:path}")
async def spa(full_path: str):
    if not FRONTEND_DIST.is_dir():
        return {"ok": True, "name": "FotoArena"}
    candidate = (FRONTEND_DIST / full_path).resolve()
    root = FRONTEND_DIST.resolve()
    if str(candidate).startswith(str(root)) and candidate.is_file():
        return FileResponse(candidate)
    index = FRONTEND_DIST / "index.html"
    if index.is_file():
        return FileResponse(index)
    return {"ok": True, "name": "FotoArena"}
