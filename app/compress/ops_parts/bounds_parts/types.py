# File: app/compress/ops_parts/bounds_parts/types.py
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# Daftar kategori kompresi yang didukung UI dan inspektor.
CATEGORIES: tuple[str, ...] = (
    "JPG / WEBP",
    "PNG",
    "PDF",
    "DOCX",
    "TXT",
    "DOC",
)

# Pemetaan ekstensi valid per kategori untuk filter dialog & validasi.
CATEGORY_EXTS: dict[str, tuple[str, ...]] = {
    "JPG / WEBP": (".jpg", ".jpeg", ".webp"),
    "PNG": (".png",),
    "PDF": (".pdf",),
    "DOCX": (".docx",),
    "TXT": (".txt",),
    "DOC": (".doc",),
}


@dataclass(slots=True)
class CompressBounds:
    """Hasil inspeksi batas dinamis file sebelum kontrol kompresi diaktifkan."""

    category: str
    path: Path
    orig_bytes: int
    min_bytes: int
    max_bytes: int
    default_target_bytes: int
    can_compress: bool
    reason: str
    notice: str
    control_mode: str  # "slider_bytes" | "zip_level" | "disabled"
    meta_summary: str
    media_bytes: int = 0
    page_count: int = 0
    dimensions: tuple[int, int] | None = None
    measured_floor: bool = False
    safe_min_bytes: int = 0
    fonts_bytes: int = 0
    fonts_count: int = 0


@dataclass(slots=True)
class CompressResult:
    """Ringkasan hasil eksekusi kompresi best-effort."""

    output_path: Path
    orig_bytes: int
    final_bytes: int
    target_bytes: int | None
    mode_used: str
    kept_original_guard: bool
    note: str


def format_size(num_bytes: int) -> str:
    """Format ukuran byte menjadi B / KB / MB yang mudah dibaca."""
    # Cegah nilai negatif saat menampilkan ukuran di label UI.
    safe_bytes = max(0, int(num_bytes))
    if safe_bytes < 1024:
        return f"{safe_bytes} B"
    kb = safe_bytes / 1024.0
    if kb < 1024:
        return f"{kb:.1f} KB"
    return f"{kb / 1024.0:.2f} MB"