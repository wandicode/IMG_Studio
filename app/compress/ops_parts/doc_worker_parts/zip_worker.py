# File: app/compress/ops_parts/doc_worker_parts/zip_worker.py
from __future__ import annotations

import io
import zipfile
from pathlib import Path


def compress_txt_to_zip(
    src: Path,
    dest: Path,
    level: int = 6,
) -> tuple[bytes, str]:
    """Kompres file TXT ke arsip ZIP menggunakan DEFLATE sesuai level (1-9)."""
    # Batasi level ke rentang valid DEFLATE (1..9).
    lvl = max(1, min(9, int(level)))
    buf = io.BytesIO()
    with zipfile.ZipFile(
        buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=lvl
    ) as zf:
        zf.write(src, arcname=src.name)
    data = buf.getvalue()
    dest.write_bytes(data)
    return data, f"zip deflate level={lvl}"