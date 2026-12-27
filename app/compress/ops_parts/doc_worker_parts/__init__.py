# File: app/compress/ops_parts/doc_worker_parts/__init__.py
from __future__ import annotations

# Re-export fungsi worker dokumen agar pemanggil internal dapat memakai satu paket.
from app.compress.ops_parts.doc_worker_parts.docx_worker import (
    SKIP_MEDIA_EXTS,
    compress_docx_media_to_target,
    fallback_docx_to_pdf,
)
from app.compress.ops_parts.doc_worker_parts.pdf_worker import compress_pdf_to_target
from app.compress.ops_parts.doc_worker_parts.zip_worker import compress_txt_to_zip

__all__ = [
    "SKIP_MEDIA_EXTS",
    "compress_docx_media_to_target",
    "compress_pdf_to_target",
    "compress_txt_to_zip",
    "fallback_docx_to_pdf",
]