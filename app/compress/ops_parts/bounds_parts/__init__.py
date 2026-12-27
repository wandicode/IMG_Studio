# File: app/compress/ops_parts/bounds_parts/__init__.py
from __future__ import annotations

# Re-export simbol publik paket bounds_parts agar import tetap ringkas.
from app.compress.ops_parts.bounds_parts.inspectors import inspect_compress_bounds
from app.compress.ops_parts.bounds_parts.types import (
    CATEGORIES,
    CATEGORY_EXTS,
    CompressBounds,
    CompressResult,
    format_size,
)

__all__ = [
    "CATEGORIES",
    "CATEGORY_EXTS",
    "CompressBounds",
    "CompressResult",
    "format_size",
    "inspect_compress_bounds",
]