# File: app/compress/__init__.py
"""Modul kompresi file terpisah (JPG/WEBP, PNG, PDF, DOCX, TXT, DOC)."""

from app.compress.ops import (
    CATEGORIES,
    CATEGORY_EXTS,
    CompressBounds,
    CompressResult,
    compress_file,
    format_size,
    inspect_compress_bounds,
)
from app.compress.tab import CompressTab

__all__ = [
    "CATEGORIES",
    "CATEGORY_EXTS",
    "CompressBounds",
    "CompressResult",
    "CompressTab",
    "compress_file",
    "format_size",
    "inspect_compress_bounds",
]