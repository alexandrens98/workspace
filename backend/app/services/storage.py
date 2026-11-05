from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

from app.config import STORAGE_DIR

WATERMARK_TEXT = "FotoArena"
PREVIEW_MAX = 1200
THUMB_MAX = 480
AVATAR_MAX = 400


def _font(size: int):
    for p in (
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def save_original(photo_id: str, data: bytes, ext: str = "jpg") -> str:
    path = STORAGE_DIR / "originals" / f"{photo_id}.{ext}"
    path.write_bytes(data)
    return str(path)


def save_avatar(user_id: str, data: bytes) -> str:
    img = Image.open(__import__("io").BytesIO(data)).convert("RGB")
    img = ImageOps.fit(img, (AVATAR_MAX, AVATAR_MAX), Image.Resampling.LANCZOS)
    path = STORAGE_DIR / "avatars" / f"{user_id}.jpg"
    img.save(path, "JPEG", quality=88)
    return f"/api/media/avatars/{user_id}.jpg"


def save_selfie(user_id: str, data: bytes) -> str:
    path = STORAGE_DIR / "selfies" / f"{user_id}.jpg"
    img = Image.open(__import__("io").BytesIO(data)).convert("RGB")
    img.save(path, "JPEG", quality=90)
    return str(path)


def make_preview(photo_id: str, data: bytes) -> tuple[str, str, int, int]:
    img = Image.open(__import__("io").BytesIO(data)).convert("RGB")
    width, height = img.size
    preview = img.copy()
    preview.thumbnail((PREVIEW_MAX, PREVIEW_MAX), Image.Resampling.LANCZOS)
    watermarked = apply_watermark(preview)
    preview_path = STORAGE_DIR / "previews" / f"{photo_id}.jpg"
    watermarked.save(preview_path, "JPEG", quality=78)

    thumb = img.copy()
    thumb.thumbnail((THUMB_MAX, THUMB_MAX), Image.Resampling.LANCZOS)
    thumb_wm = apply_watermark(thumb, density=0.6)
    thumb_path = STORAGE_DIR / "previews" / f"{photo_id}_thumb.jpg"
    thumb_wm.save(thumb_path, "JPEG", quality=72)
    return (
        f"/api/media/previews/{photo_id}.jpg",
        f"/api/media/previews/{photo_id}_thumb.jpg",
        width,
        height,
    )


def apply_watermark(img: Image.Image, density: float = 1.0) -> Image.Image:
    base = img.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    w, h = base.size
    size = max(18, int(min(w, h) * 0.055 * density))
    font = _font(size)
    text = WATERMARK_TEXT
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    step_x = max(tw + 80, int(w * 0.35))
    step_y = max(th + 70, int(h * 0.28))
    for y in range(-h, h * 2, step_y):
        for x in range(-w, w * 2, step_x):
            draw.text((x, y), text, font=font, fill=(255, 255, 255, 55))
    rotated = overlay.rotate(28, expand=False, resample=Image.Resampling.BICUBIC)
    composed = Image.alpha_composite(base, rotated)
    darkened = ImageEnhance.Brightness(composed.convert("RGB")).enhance(0.92)
    return darkened


def original_path(photo_id: str) -> Path | None:
    for ext in ("jpg", "jpeg", "png", "webp"):
        p = STORAGE_DIR / "originals" / f"{photo_id}.{ext}"
        if p.exists():
            return p
    return None


def delete_photo_files(photo_id: str) -> None:
    orig = original_path(photo_id)
    if orig and orig.exists():
        orig.unlink()
    for name in (f"{photo_id}.jpg", f"{photo_id}_thumb.jpg"):
        preview = STORAGE_DIR / "previews" / name
        if preview.exists():
            preview.unlink()
