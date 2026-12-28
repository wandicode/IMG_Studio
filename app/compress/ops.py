# File: app/compress/ops.py
from __future__ import annotations
"""Koordinator kompresi file berdasarkan kategori dan batas yang diuji."""

from pathlib import Path

# Ambil seluruh kontrak data, inspektor, dan worker dari subpaket ops_parts.
from app.compress.ops_parts import (
    CATEGORIES,
    CATEGORY_EXTS,
    CompressBounds,
    CompressResult,
    compress_docx_media_to_target,
    compress_image_to_target,
    compress_pdf_to_target,
    compress_txt_to_zip,
    fallback_docx_to_pdf,
    format_size,
    inspect_compress_bounds,
)


def compress_file(
    bounds: CompressBounds,
    output_path: str | Path,
    target_bytes: int | None = None,
    zip_level: int = 6,
    allow_docx_pdf_fallback: bool = False,
) -> CompressResult:
    """Jalankan kompresi best-effort sesuai batas file dan lindungi agar tidak membengkak."""
    src = bounds.path
    dest = Path(output_path)
    # Pastikan direktori tujuan sudah ada sebelum menulis file hasil kompresi.
    dest.parent.mkdir(parents=True, exist_ok=True)
    orig_bytes = bounds.orig_bytes

    # Hentikan lebih awal jika hasil inspeksi menyatakan file tidak layak dikompres.
    if not bounds.can_compress:
        raise RuntimeError(bounds.notice)

    # Jalur khusus TXT: tidak memakai target byte slider, langsung arsip ZIP.
    if bounds.category == "TXT":
        zip_dest = compress_txt_to_zip(src, dest, zip_level=zip_level)
        final_bytes = zip_dest.stat().st_size
        return CompressResult(
            output_path=zip_dest,
            orig_bytes=orig_bytes,
            final_bytes=final_bytes,
            target_bytes=target_bytes,
            mode_used=f"ZIP level {max(1, min(9, int(zip_level)))}",
            kept_original_guard=False,
            note=f"Diarsipkan ke ZIP ({format_size(final_bytes)}).",
        )

    # Normalisasi target agar selalu berada dalam rentang [min_bytes, max_bytes].
    target = int(target_bytes if target_bytes is not None else bounds.default_target_bytes)
    target = max(bounds.min_bytes, min(bounds.max_bytes, target))

    # Dispatch kompresi berdasarkan kategori file yang sudah tervalidasi.
    if bounds.category == "JPG / WEBP":
        fmt = "WEBP" if src.suffix.lower() == ".webp" else "JPEG"
        data, note = compress_image_to_target(src, dest, target, fmt=fmt)
        mode_used = fmt
    elif bounds.category == "PNG":
        data, note = compress_image_to_target(src, dest, target, fmt="PNG")
        mode_used = "PNG best-effort"
    elif bounds.category == "PDF":
        data, note = compress_pdf_to_target(src, dest, target)
        mode_used = note
    elif bounds.category == "DOCX":
        # Gunakan batas aman sebagai ambang pemisah antara re-encode aman dan agresif.
        safe_min = bounds.safe_min_bytes or bounds.min_bytes
        data, note = compress_docx_media_to_target(
            src,
            dest,
            target,
            safe_min_bytes=safe_min,
        )
        mode_used = "DOCX media"
        # Fallback ke PDF hanya aktif jika diizinkan dan hasil DOCX masih di atas target.
        if len(data) > target and allow_docx_pdf_fallback:
            new_dest, new_data = fallback_docx_to_pdf(src, dest, data)
            if new_dest != dest:
                dest, data = new_dest, new_data
                mode_used = "DOCX -> PDF fallback"
                note = "Fallback ke PDF karena target lebih kecil dari batas DOCX."
    else:
        raise RuntimeError(bounds.notice)

    # Guard ukuran mencegah kompresi "maju mundur": versi baru tidak boleh
    # menggantikan sumber hanya demi memenuhi target yang tidak realistis.
    if len(data) >= orig_bytes:
        try:
            if dest != src:
                dest.unlink(missing_ok=True)
        except OSError:
            pass
        return CompressResult(
            output_path=src,
            orig_bytes=orig_bytes,
            final_bytes=orig_bytes,
            target_bytes=target,
            mode_used=mode_used,
            kept_original_guard=True,
            note=(
                "Tidak ada kandidat kompres PDF yang lebih kecil dari file asli. "
                "File asli dipertahankan dan file duplikat tidak dibuat."
                if bounds.category == "PDF"
                else "Hasil kompres tidak lebih kecil dari file asli; file asli dipertahankan."
            ),
        )

    if bounds.category == "PDF":
        dest.write_bytes(data)

    return CompressResult(
        output_path=dest,
        orig_bytes=orig_bytes,
        final_bytes=len(data),
        target_bytes=target,
        mode_used=mode_used,
        kept_original_guard=False,
        note=note,
    )


# Ekspor simbol publik modul agar API kompresi tetap jelas dan terkontrol.
__all__ = [
    "CATEGORIES",
    "CATEGORY_EXTS",
    "CompressBounds",
    "CompressResult",
    "compress_file",
    "format_size",
    "inspect_compress_bounds",
]