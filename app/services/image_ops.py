from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageOps

from app.services.signature_ops import (
    remove_signature_bg,
    remove_small_specks,
    trim_transparent,
)


def load_image(path: str | Path) -> Image.Image:
    # Terapkan orientasi EXIF agar foto HP/WhatsApp tidak otomatis miring
    with Image.open(path) as img:
        return ImageOps.exif_transpose(img).convert("RGBA")


def rotate_image(img: Image.Image, angle_cw: int) -> Image.Image:
    angle = angle_cw % 360
    if angle == 0:
        return img.copy()
    # Tanda minus pada rotate() dipakai agar arah putar sesuai searah jarum jam
    return img.rotate(-angle, expand=True, resample=Image.Resampling.BICUBIC)


def resize_image(
    img: Image.Image,
    width: int | None = None,
    height: int | None = None,
) -> Image.Image:
    orig_w, orig_h = img.size
    if not width and not height:
        return img.copy()

    if width and not height:
        height = max(1, round(orig_h * (width / orig_w)))
    elif height and not width:
        width = max(1, round(orig_w * (height / orig_h)))

    return img.resize((int(width), int(height)), Image.Resampling.LANCZOS)


def make_checkerboard_preview(
    rgba_img: Image.Image,
    max_size: tuple[int, int] = (520, 320),
    cell_size: int = 12,
) -> Image.Image:
    base = rgba_img.convert("RGBA").copy()
    base.thumbnail(max_size, Image.Resampling.LANCZOS)
    w, h = base.size

    # Bangun pola papan catur sebagai indikator visual area transparan
    board = Image.new("RGBA", (w, h), (235, 235, 235, 255))
    b_px = board.load()
    for y in range(h):
        for x in range(w):
            is_dark = ((x // cell_size) + (y // cell_size)) % 2 == 1
            b_px[x, y] = (195, 195, 195, 255) if is_dark else (245, 245, 245, 255)

    return Image.alpha_composite(board, base)


def save_image(
    img: Image.Image,
    output_path: str | Path,
    fmt: str = "PNG",
    quality: int = 85,
) -> Path:
    dest = Path(output_path)
    fmt_upper = fmt.upper()
    q = max(10, min(98, int(quality)))

    if fmt_upper in ("JPG", "JPEG"):
        # JPEG tidak mendukung transparansi, jadi kompositkan dulu ke latar putih
        canvas = Image.new("RGB", img.size, (255, 255, 255))
        rgba = img.convert("RGBA")
        canvas.paste(rgba, mask=rgba.split()[3])
        canvas.save(dest, format="JPEG", quality=q, optimize=True)
    elif fmt_upper == "WEBP":
        img.convert("RGBA").save(dest, format="WEBP", quality=q, method=6)
    else:
        img.convert("RGBA").save(dest, format="PNG", optimize=True)

    return dest


__all__ = [
    "load_image",
    "rotate_image",
    "resize_image",
    "make_checkerboard_preview",
    "save_image",
    "trim_transparent",
    "remove_small_specks",
    "remove_signature_bg",
]