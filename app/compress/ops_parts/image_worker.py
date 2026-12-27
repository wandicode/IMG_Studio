# File: app/compress/ops_parts/image_worker.py
from __future__ import annotations

import io
from pathlib import Path
from PIL import Image, ImageOps


def _encode_image_candidate(
    img: Image.Image,
    fmt: str,
    quality: int,
    scale: float,
) -> bytes:
    """Encode satu kandidat gambar pada skala dan kualitas tertentu lalu kembalikan bytes."""
    w, h = img.size
    # Jaga dimensi minimum 120px agar hasil downscale ekstrem tidak hancur total.
    nw = max(120, int(round(w * scale)))
    nh = max(120, int(round(h * scale)))
    work = img.resize((nw, nh), Image.Resampling.LANCZOS) if scale < 0.999 else img

    buf = io.BytesIO()
    fmt_u = fmt.upper()
    if fmt_u in ("JPG", "JPEG"):
        # Ratakan alpha ke latar putih karena format JPEG tidak mendukung transparansi.
        if work.mode in ("RGBA", "LA") or (work.mode == "P" and "transparency" in work.info):
            rgba = work.convert("RGBA")
            bg = Image.new("RGB", rgba.size, (255, 255, 255))
            bg.paste(rgba, mask=rgba.split()[3])
            rgb = bg
        else:
            rgb = work.convert("RGB")
        rgb.save(buf, format="JPEG", quality=quality, optimize=True)
    elif fmt_u == "WEBP":
        # method=6 memberi kompresi WEBP lebih rapat dengan biaya waktu encode lebih tinggi.
        work.convert("RGBA").save(buf, format="WEBP", quality=quality, method=6)
    else:
        # PNG best-effort: kuantisasi palet saat kualitas rendah (mengorbankan alpha bila ada).
        rgba = work.convert("RGBA")
        if quality < 85:
            colors = max(32, min(256, int((quality / 100.0) * 256)))
            quant = rgba.convert("RGB").quantize(colors=colors, method=Image.Quantize.FASTOCTREE)
            quant.save(buf, format="PNG", optimize=True)
        else:
            rgba.save(buf, format="PNG", optimize=True)

    # Tutup salinan hasil resize jika berbeda dari objek sumber.
    if work is not img:
        try:
            work.close()
        except Exception:
            pass

    return buf.getvalue()


def compress_image_to_target(
    src: Path,
    dest: Path,
    target_bytes: int,
    fmt: str,
) -> tuple[bytes, str]:
    """Cari kombinasi skala & kualitas terkecil yang memenuhi target atau best-effort."""
    with Image.open(src) as raw:
        # Hormati orientasi EXIF agar hasil kompresi tidak berputar.
        base = ImageOps.exif_transpose(raw)

    best_data: bytes | None = None
    # Prioritaskan pertahankan resolusi dulu (scale turun bertahap), lalu turunkan quality.
    qualities = [90, 82, 74, 65, 55, 45, 35]
    scales = [1.0, 0.85, 0.72, 0.60, 0.48, 0.36]

    try:
        for scale in scales:
            for q in qualities:
                data = _encode_image_candidate(base, fmt=fmt, quality=q, scale=scale)
                if best_data is None or len(data) < len(best_data):
                    best_data = data
                # Hentikan pencarian lebih awal begitu ukuran memenuhi target.
                if len(data) <= target_bytes:
                    dest.write_bytes(data)
                    return data, f"q={q}, scale={scale:.2f}"

        assert best_data is not None
        # Fallback best-effort: simpan kandidat terkecil bila target belum tercapai.
        dest.write_bytes(best_data)
        return best_data, "best-effort minimum"
    finally:
        if base is not None:
            try:
                base.close()
            except Exception:
                pass