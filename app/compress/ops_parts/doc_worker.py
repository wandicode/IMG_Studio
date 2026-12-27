# File: app/compress/ops_parts/doc_worker.py
from __future__ import annotations

# Facade kompatibilitas: menjaga import lama dari app.compress.ops_parts.doc_worker tetap jalan.
from app.compress.ops_parts.doc_worker_parts import (
    SKIP_MEDIA_EXTS,
    compress_docx_media_to_target,
    compress_pdf_to_target,
    compress_txt_to_zip,
    fallback_docx_to_pdf,
)

__all__ = [
    "SKIP_MEDIA_EXTS",
    "compress_docx_media_to_target",
    "compress_pdf_to_target",
    "compress_txt_to_zip",
    "fallback_docx_to_pdf",
]