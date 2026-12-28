# File: app/compress/ops_parts/bounds_parts/inspectors.py
from __future__ import annotations
"""Inspeksi batas kompresi untuk gambar, PDF, dan DOCX."""

from pathlib import Path
from PIL import Image, ImageOps

from app.compress.ops_parts.bounds_parts.probes import (
    inspect_docx_entries,
    inspect_pdf_meta,
    probe_image_floor_bytes,
    probe_pdf_structural_bytes,
    probe_pdf_raster_floor_bytes,
)
from app.compress.ops_parts.bounds_parts.types import (
    CATEGORIES,
    CompressBounds,
    format_size,
)


def _bounds_image(src: Path, cat: str, orig_bytes: int) -> CompressBounds:
    """Hitung batas kompresi dinamis untuk kategori JPG / WEBP dan PNG."""
    with Image.open(src) as img:
        w, h = ImageOps.exif_transpose(img).size

    # Guard file kecil: PNG butuh ambang lebih tinggi karena kompresi lossless terbatas.
    min_small = 64 * 1024 if cat == "JPG / WEBP" else 120 * 1024
    if orig_bytes <= min_small:
        msg = (
            f"Gambar sudah sangat kecil ({format_size(orig_bytes)}) dan sulit ditekan lebih jauh."
            if cat == "JPG / WEBP"
            else f"PNG sudah sangat kecil ({format_size(orig_bytes)}); kompres PNG murni tidak efektif."
        )
        return CompressBounds(
            category=cat,
            path=src,
            orig_bytes=orig_bytes,
            min_bytes=orig_bytes,
            max_bytes=orig_bytes,
            default_target_bytes=orig_bytes,
            can_compress=False,
            reason="already_minimal",
            notice=msg,
            control_mode="disabled",
            meta_summary=f"{w}x{h} px • {format_size(orig_bytes)}",
            dimensions=(w, h),
            safe_min_bytes=orig_bytes,
        )

    fmt = "WEBP" if src.suffix.lower() == ".webp" else ("JPEG" if cat == "JPG / WEBP" else "PNG")
    probe_bytes = probe_image_floor_bytes(src, fmt=fmt)
    floor_bytes = 32 * 1024
    est_ratio = 0.05 if cat == "JPG / WEBP" else 0.50
    est_min = max(
        48 * 1024 if cat == "PNG" else floor_bytes,
        min(orig_bytes, int(orig_bytes * est_ratio)),
    )

    # Prioritaskan hasil probe terukur bila benar-benar lebih kecil dari ukuran asli.
    measured_floor = False
    if probe_bytes is not None and probe_bytes < orig_bytes:
        min_bytes = max(floor_bytes, min(orig_bytes, probe_bytes))
        measured_floor = True
    else:
        min_bytes = est_min

    if min_bytes >= int(orig_bytes * 0.95):
        return CompressBounds(
            category=cat,
            path=src,
            orig_bytes=orig_bytes,
            min_bytes=orig_bytes,
            max_bytes=orig_bytes,
            default_target_bytes=orig_bytes,
            can_compress=False,
            reason="already_minimal",
            notice=f"Gambar sudah mendekati batas minimum ({format_size(orig_bytes)}).",
            control_mode="disabled",
            meta_summary=f"{w}x{h} px • {format_size(orig_bytes)}",
            dimensions=(w, h),
            measured_floor=measured_floor,
            safe_min_bytes=orig_bytes,
        )

    # Pisahkan ambang batas aman (safe_min_bytes) dari batas bawah agresif (min_bytes).
    safe_ratio = 0.45 if cat == "JPG / WEBP" else 0.60
    default_ratio = 0.65 if cat == "JPG / WEBP" else 0.75
    safe_min_bytes = max(min_bytes, min(orig_bytes, int(orig_bytes * safe_ratio)))
    default_target = max(safe_min_bytes, int(orig_bytes * default_ratio))
    label_mode = "terukur" if measured_floor else "estimasi"
    prefix = "Batas kompres" if cat == "JPG / WEBP" else "Batas PNG"

    return CompressBounds(
        category=cat,
        path=src,
        orig_bytes=orig_bytes,
        min_bytes=min_bytes,
        max_bytes=orig_bytes,
        default_target_bytes=default_target,
        can_compress=True,
        reason="ok",
        notice=f"{prefix} ({label_mode}): {format_size(min_bytes)} s/d {format_size(orig_bytes)}.",
        control_mode="slider_bytes",
        meta_summary=f"{w}x{h} px • Min {label_mode} {format_size(min_bytes)}",
        dimensions=(w, h),
        measured_floor=measured_floor,
        safe_min_bytes=safe_min_bytes,
    )


def _bounds_pdf(src: Path, orig_bytes: int) -> CompressBounds:
    """Hitung batas kompresi dinamis untuk PDF berdasarkan tipe konten & probe raster."""
    page_count, has_text = inspect_pdf_meta(src)
    # File sangat kecil tidak diberikan slider aktif karena guard utama sudah
    # menjamin bahwa hasil duplikat tidak boleh lebih besar atau setara sumber.
    if orig_bytes <= 100 * 1024:
        return CompressBounds(
            category="PDF",
            path=src,
            orig_bytes=orig_bytes,
            min_bytes=orig_bytes,
            max_bytes=orig_bytes,
            default_target_bytes=orig_bytes,
            can_compress=False,
            reason="already_minimal",
            notice=f"PDF sudah sangat kecil ({format_size(orig_bytes)}) dan tidak bisa ditekan lebih jauh.",
            control_mode="disabled",
            meta_summary=f"{page_count} hal • {format_size(orig_bytes)}",
            page_count=page_count,
            safe_min_bytes=orig_bytes,
        )

    # PDF berbasis teks/vektor lebih sulit ditekan lewat rasterisasi dibanding hasil scan.
    structural_probe = probe_pdf_structural_bytes(src)
    if structural_probe is not None:
        min_bytes = min(orig_bytes, max(32 * 1024, structural_probe))
        measured_floor = True
        label_mode = "terukur struktural"
    else:
        ratio = 0.60 if has_text else 0.25
        est_min = max(64 * 1024, min(orig_bytes, int(orig_bytes * ratio)))
        probe_bytes = probe_pdf_raster_floor_bytes(src, page_count=page_count)
        measured_floor = False
        if probe_bytes is not None:
            measured_floor = True
            min_bytes = min(orig_bytes, max(32 * 1024, probe_bytes))
            label_mode = "terukur raster"
        else:
            min_bytes = est_min
            label_mode = "estimasi"

    mode_hint = "teks/vektor" if has_text else "scan/gambar"
    if min_bytes >= int(orig_bytes * 0.95):
        return CompressBounds(
            category="PDF",
            path=src,
            orig_bytes=orig_bytes,
            min_bytes=orig_bytes,
            max_bytes=orig_bytes,
            default_target_bytes=orig_bytes,
            can_compress=False,
            reason="raster_larger_than_source",
            notice=(
                f"PDF ({mode_hint}) di kandidat paling rendah ({format_size(min_bytes)}) "
                f"tidak lebih kecil dari file asli ({format_size(orig_bytes)})."
            ),
            control_mode="disabled",
            meta_summary=f"{page_count} hal ({mode_hint}) • Lantai {format_size(min_bytes)}",
            page_count=page_count,
            measured_floor=measured_floor,
            safe_min_bytes=orig_bytes,
        )

    safe_min_bytes = max(min_bytes, min(orig_bytes, int(orig_bytes * 0.55)))
    default_target = max(safe_min_bytes, int(orig_bytes * 0.75))

    return CompressBounds(
        category="PDF",
        path=src,
        orig_bytes=orig_bytes,
        min_bytes=min_bytes,
        max_bytes=orig_bytes,
        default_target_bytes=default_target,
        can_compress=True,
        reason="ok",
        notice=f"PDF ({mode_hint}): batas {label_mode} {format_size(min_bytes)} s/d {format_size(orig_bytes)}.",
        control_mode="slider_bytes",
        meta_summary=f"{page_count} hal ({mode_hint}) • Min {label_mode} {format_size(min_bytes)}",
        page_count=page_count,
        measured_floor=measured_floor,
        safe_min_bytes=safe_min_bytes,
    )


def _bounds_docx(src: Path, orig_bytes: int) -> CompressBounds:
    """Hitung batas kompresi DOCX dengan mempertimbangkan aset media & font tersemat."""
    media_bytes, media_count, fonts_bytes, fonts_count = inspect_docx_entries(src)
    font_summary = f" • Font {format_size(fonts_bytes)} ({fonts_count})" if fonts_count > 0 else ""

    if media_bytes <= 32 * 1024:
        # Bedakan alasan antara dokumen dominan teks vs dominan font tersemat.
        reason = "fonts_dominant_docx" if fonts_bytes > 256 * 1024 else "no_media_in_docx"
        notice = (
            f"DOCX didominasi font tersemat ({format_size(fonts_bytes)}); "
            f"kompresi media tidak akan banyak menurunkan ukuran."
            if reason == "fonts_dominant_docx"
            else "DOCX dominan teks (media gambar minim); kompres media tidak memberi penghematan berarti."
        )
        return CompressBounds(
            category="DOCX",
            path=src,
            orig_bytes=orig_bytes,
            min_bytes=orig_bytes,
            max_bytes=orig_bytes,
            default_target_bytes=orig_bytes,
            can_compress=False,
            reason=reason,
            notice=notice,
            control_mode="disabled",
            meta_summary=f"Media {format_size(media_bytes)} ({media_count} file){font_summary}",
            media_bytes=media_bytes,
            fonts_bytes=fonts_bytes,
            fonts_count=fonts_count,
            safe_min_bytes=orig_bytes,
        )

    # Estimasi batas bawah mengasumsikan bagian non-media (XML & font) tidak dihapus.
    min_bytes = min(orig_bytes, max(64 * 1024, orig_bytes - int(media_bytes * 0.75)))
    safe_min_bytes = max(min_bytes, min(orig_bytes, orig_bytes - int(media_bytes * 0.45)))
    default_target = max(safe_min_bytes, int(orig_bytes * 0.80))

    if fonts_bytes > media_bytes and fonts_bytes > 256 * 1024:
        notice = (
            f"DOCX ({media_count} media): bobot utama berasal dari font tersemat "
            f"({format_size(fonts_bytes)}), bukan gambar. Estimasi {format_size(min_bytes)} s/d {format_size(orig_bytes)}."
        )
    else:
        notice = (
            f"DOCX ({media_count} media): estimasi batas {format_size(min_bytes)} "
            f"s/d {format_size(orig_bytes)}."
        )

    return CompressBounds(
        category="DOCX",
        path=src,
        orig_bytes=orig_bytes,
        min_bytes=min_bytes,
        max_bytes=orig_bytes,
        default_target_bytes=default_target,
        can_compress=True,
        reason="ok",
        notice=notice,
        control_mode="slider_bytes",
        meta_summary=(
            f"Media {format_size(media_bytes)} ({media_count} file)"
            f"{font_summary} • Min estimasi {format_size(min_bytes)}"
        ),
        media_bytes=media_bytes,
        fonts_bytes=fonts_bytes,
        fonts_count=fonts_count,
        safe_min_bytes=safe_min_bytes,
    )


def inspect_compress_bounds(path: str | Path, category: str) -> CompressBounds:
    """Titik masuk inspeksi batas kompresi berdasarkan kategori file."""
    src = Path(path)
    if not src.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {src}")

    orig_bytes = src.stat().st_size
    cat = category if category in CATEGORIES else "JPG / WEBP"

    # Guard global untuk file sangat kecil agar tidak diproses sia-sia.
    if orig_bytes <= 8 * 1024:
        return CompressBounds(
            category=cat,
            path=src,
            orig_bytes=orig_bytes,
            min_bytes=orig_bytes,
            max_bytes=orig_bytes,
            default_target_bytes=orig_bytes,
            can_compress=False,
            reason="already_minimal",
            notice=f"File sudah sangat kecil ({format_size(orig_bytes)}) dan tidak perlu dikompres lagi.",
            control_mode="disabled",
            meta_summary=f"Ukuran asli: {format_size(orig_bytes)}",
            safe_min_bytes=orig_bytes,
        )

    if cat in ("JPG / WEBP", "PNG"):
        return _bounds_image(src, cat, orig_bytes)
    if cat == "PDF":
        return _bounds_pdf(src, orig_bytes)
    if cat == "DOCX":
        return _bounds_docx(src, orig_bytes)
    if cat == "TXT":
        if orig_bytes <= 16 * 1024:
            return CompressBounds(
                category=cat,
                path=src,
                orig_bytes=orig_bytes,
                min_bytes=orig_bytes,
                max_bytes=orig_bytes,
                default_target_bytes=orig_bytes,
                can_compress=False,
                reason="already_minimal",
                notice=f"File TXT sudah sangat kecil ({format_size(orig_bytes)}).",
                control_mode="disabled",
                meta_summary=f"Ukuran asli: {format_size(orig_bytes)}",
                safe_min_bytes=orig_bytes,
            )
        est_min = max(1024, int(orig_bytes * 0.25))
        return CompressBounds(
            category=cat,
            path=src,
            orig_bytes=orig_bytes,
            min_bytes=est_min,
            max_bytes=orig_bytes,
            default_target_bytes=int(orig_bytes * 0.5),
            can_compress=True,
            reason="ok",
            notice="TXT tidak memakai resolusi; gunakan level ZIP (1–9) untuk mengecilkan ukuran.",
            control_mode="zip_level",
            meta_summary=f"Arsip ZIP • Asli {format_size(orig_bytes)}",
            safe_min_bytes=est_min,
        )

    # Format .doc lama dikunci karena kompresi langsung tidak didukung.
    return CompressBounds(
        category=cat,
        path=src,
        orig_bytes=orig_bytes,
        min_bytes=orig_bytes,
        max_bytes=orig_bytes,
        default_target_bytes=orig_bytes,
        can_compress=False,
        reason="legacy_doc",
        notice="Format .doc lama tidak didukung untuk kompres langsung. Konversi ke .docx atau .pdf terlebih dahulu.",
        control_mode="disabled",
        meta_summary=f"Format legacy • {format_size(orig_bytes)}",
        safe_min_bytes=orig_bytes,
    )