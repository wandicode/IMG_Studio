# File: app/compress/tab_parts/__init__.py
from __future__ import annotations

# Re-export mixin internal tab kompresi.
from app.compress.tab_parts.controller import CompressTabControllerMixin
from app.compress.tab_parts.layout import CompressTabLayoutMixin
from app.compress.tab_parts.slider_view import CompressTabSliderViewMixin

__all__ = [
    "CompressTabControllerMixin",
    "CompressTabLayoutMixin",
    "CompressTabSliderViewMixin",
]