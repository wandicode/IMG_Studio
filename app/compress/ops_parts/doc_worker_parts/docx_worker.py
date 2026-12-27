# File: app/compress/ops_parts/doc_worker_parts/docx_worker.py
from __future__ import annotations

import io
import zipfile
from pathlib import Path
from PIL import Image, ImageOps

from app.compress.ops_parts.doc_worker_parts.pdf_worker import compress_pdf_to_target

# Format vektor/metafile dilewati agar struktur referensi XML DOCX tidak rusak.
SKIP_MEDIA_EXTS = (".emf", ".wmf", ".svg")


def _best_png_bytes(im: Image.Image, colors: int | None) -> bytes:
    """Pilih representasi PNG terkecil (RGBA/RGB asli vs palet terkuantisasi)."""
    candidates: list[bytes] = []

    buf_raw = io.BytesIO()
    im.save(buf_raw, format="PNG", optimize=True, compress_level=9)
    candidates.append(buf_raw.getvalue())

    if colors is not None:
        try:
            # Kuantisasi palet hanya dicoba pada gambar tanpa alpha agar transparansi aman.
            base = im.convert("RGB") if im.mode != "RGB" else im
            quant = base.quantize(colors=colors, method=Image.Quantize.FASTOCTREE)
            buf_q = io.BytesIO()
            quant.save(buf_q, format="PNG", optimize=True, compress_level=9)
            candidates.append(buf_q.getvalue())
        except Exception:
            pass

    return min(candidates, key=len)


def _reencode_docx_media(
    raw: bytes,
    low_name: str,
    quality: int,
    max_dim: int,
    allow_png_quantize: bool,
) -> bytes:
    """Re-encode satu aset media DOCX dengan mempertahankan ekstensi aslinya."""
    with Image.open(io.BytesIO(raw)) as im:
        # Normalkan orientasi EXIF agar gambar di dalam dokumen tidak berputar.
        work = ImageOps.exif_transpose(im)
        out_img = io.BytesIO()

        if low_name.endswith(".png"):
            has_alpha = work.mode in ("RGBA", "LA") or (
                work.mode == "P" and "transparency" in work.info
            )
            if has_alpha:
                rgba = work.convert("RGBA")
                rgba.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
                candidate = _best_png_bytes(rgba, colors=None)
            else:
                rgb = work.convert("RGB")
                rgb.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
                colors = (128 if quality <= 42 else 256) if allow_png_quantize else None
                candidate = _best_png_bytes(rgb, colors=colors)
            # Guard anti-bengkak: simpan byte asli jika hasil re-encode malah lebih besar.
            return candidate if len(candidate) < len(raw) else raw

        if low_name.endswith(".webp"):
            rgba = work.convert("RGBA")
            rgba.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
            rgba.save(out_img, format="WEBP", quality=quality, method=4)
            candidate = out_img.getvalue()
            return candidate if len(candidate) < len(raw) else raw

        rgb = work.convert("RGB")
        rgb.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        rgb.save(out_img, format="JPEG", quality=quality, optimize=True)
        candidate = out_img.getvalue()
        return candidate if len(candidate) < len(raw) else raw


def compress_docx_media_to_target(
    src: Path,
    dest: Path,
    target_bytes: int,
    safe_min_bytes: int | None = None,
) -> tuple[bytes, str]:
    """Kompres media DOCX bertahap: hormati zona aman bila target di atasnya."""
    safe_plans: list[tuple[int, int, bool, str]] = [
        (82, 1600, False, "media aman q=82"),
        (72, 1600, False, "media aman q=72"),
        (62, 1600, False, "media aman q=62"),
    ]
    aggressive_plans: list[tuple[int, int, bool, str]] = [
        (52, 1280, True, "media agresif q=52 1280px"),
        (42, 1024, True, "media agresif q=42 1024px"),
        (34, 900, True, "media agresif q=34 900px"),
        (28, 768, True, "media agresif q=28 768px"),
    ]

    # Mode agresif (downscale & kuantisasi PNG) hanya dibuka jika target di bawah batas aman.
    allow_aggressive = safe_min_bytes is None or target_bytes < safe_min_bytes
    plans = safe_plans + (aggressive_plans if allow_aggressive else [])

    best_bytes: bytes | None = None
    best_note = "media dikompres"

    for quality, max_dim, allow_png_quantize, label in plans:
        buf = io.BytesIO()
        with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(
            buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
        ) as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                low = item.filename.lower()
                is_media = low.startswith("word/media/") and not item.is_dir()
                is_skippable = low.endswith(SKIP_MEDIA_EXTS)

                if is_media and not is_skippable and low.endswith(
                    (".jpg", ".jpeg", ".png", ".webp")
                ):
                    try:
                        raw = _reencode_docx_media(
                            raw=raw,
                            low_name=low,
                            quality=quality,
                            max_dim=max_dim,
                            allow_png_quantize=allow_png_quantize,
                        )
                    except Exception:
                        # Jika satu aset gagal di-decode, biarkan aset aslinya tetap utuh.
                        pass

                # Salin entry non-media (XML, rels, font) apa adanya agar dokumen tetap valid.
                zout.writestr(item, raw)

        data = buf.getvalue()
        if best_bytes is None or len(data) < len(best_bytes):
            best_bytes = data
            best_note = label
        if len(data) <= target_bytes:
            dest.write_bytes(data)
            return data, label

    assert best_bytes is not None
    dest.write_bytes(best_bytes)
    return best_bytes, best_note


def fallback_docx_to_pdf(
    src: Path,
    dest: Path,
    target_bytes: int | None = None,
) -> tuple[bytes, str]:
    """Fallback konversi DOCX -> PDF lalu kompres best-effort jika diizinkan."""
    # Samakan ekstensi tujuan ke .pdf agar hasil konversi tidak tertukar ekstensinya.
    pdf_dest = dest.with_suffix(".pdf") if dest.suffix.lower() != ".pdf" else dest
    converted = False

    try:
        from app.services.docx_fallback import convert_docx_to_pdf  # type: ignore[import-not-found]

        convert_docx_to_pdf(src, pdf_dest)
        converted = pdf_dest.exists()
    except Exception:
        converted = False

    if not converted:
        raise RuntimeError(
            "Fallback DOCX -> PDF gagal atau LibreOffice/converter tidak tersedia."
        )

    if target_bytes is not None and target_bytes > 0:
        data, note = compress_pdf_to_target(pdf_dest, pdf_dest, target_bytes)
        return data, f"fallback pdf ({note})"

    data = pdf_dest.read_bytes()
    return data, "fallback pdf"