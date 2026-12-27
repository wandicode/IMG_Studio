# File: app/compress/ops_parts/bounds.py
from __future__ import annotations

# Facade kompatibilitas: menjaga import lama dari app.compress.ops_parts.bounds tetap berfungsi.
from app.compress.ops_parts.bounds_parts import (
    CATEGORIES,
    CATEGORY_EXTS,
    CompressBounds,
    CompressResult,
    format_size,
    inspect_compress_bounds,
)

__all__ = [
    "CATEGORIES",
    "CATEGORY_EXTS",
    "CompressBounds",
    "CompressResult",
    "format_size",
    "inspect_compress_bounds",
]