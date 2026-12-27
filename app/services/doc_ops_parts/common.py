# File: app/services/doc_ops_parts/common.py
from __future__ import annotations

import shutil
from pathlib import Path

# Ukuran halaman standar dalam satuan point PDF (1 inch = 72 pt).
PAGE_SIZES_PT: dict[str, tuple[float, float]] = {
    "A4": (595.28, 841.89),
    "LETTER": (612.0, 792.0),
    "F4": (609.45, 935.43),
}

EXCEL_EXTS = {".xlsx", ".xlsm", ".xls", ".csv"}


def find_libreoffice() -> str | None:
    """Cari binary LibreOffice / soffice di PATH atau lokasi instalasi umum Windows."""
    found = shutil.which("soffice") or shutil.which("libreoffice")
    if found:
        return found

    candidates = [
        Path(r"C:\Program Files\LibreOffice\program\soffice.exe"),
        Path(r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"),
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    return None