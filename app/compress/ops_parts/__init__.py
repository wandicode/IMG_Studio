# File: app/compress/ops_parts/__init__.py
"""Sub-modul internal untuk inspeksi batas dan pekerja kompresi."""

from app.compress.ops_parts.bounds import (
    CATEGORIES,
    CATEGORY_EXTS,
    CompressBounds,
    CompressResult,
    format_size,
    inspect_compress_bounds,
)
from app.compress.ops_parts.doc_worker import (
    compress_docx_media_to_target,
    compress_pdf_to_target,
    compress_txt_to_zip,
    fallback_docx_to_pdf,
)
from app.compress.ops_parts.image_worker import compress_image_to_target

__all__ = [
    "CATEGORIES",
    "CATEGORY_EXTS",
    "CompressBounds",
    "CompressResult",
    "compress_docx_media_to_target",
    "compress_image_to_target",
    "compress_pdf_to_target",
    "compress_txt_to_zip",
    "fallback_docx_to_pdf",
    "format_size",
    "inspect_compress_bounds",
]