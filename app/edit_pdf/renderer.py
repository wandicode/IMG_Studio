from __future__ import annotations
"""Rendering PDF cepat, tajam, dan thumbnail untuk Edit PDF."""

from pathlib import Path
from typing import Optional

from PIL import Image

from app.edit_pdf.models import PageRenderCache


class PdfRenderer:
    """Pemuatan dan rendering PDF menggunakan pypdfium2."""

    def __init__(self) -> None:
        self.path: Optional[Path] = None
        self._fitz_doc = None
        self._pdfium_doc = None
        self.preview_cache: dict[tuple[int, float], PageRenderCache] = {}
        self.thumbnail_cache: dict[int, Image.Image] = {}

    def load(self, path: str | Path) -> tuple[list[float], list[float], list[int]]:
        """Buka PDF dan kembalikan ukuran serta rotasi halaman."""
        src = Path(path)
        if not src.exists():
            raise FileNotFoundError(f"File PDF tidak ditemukan: {src}")
        if src.suffix.lower() != ".pdf":
            raise ValueError("Hanya file .pdf yang didukung.")
        try:
            import pypdfium2 as pdfium
        except ImportError as exc:
            raise RuntimeError("Preview PDF membutuhkan paket pypdfium2.") from exc
        try:
            import pymupdf
        except ImportError as exc:
            raise RuntimeError("Metadata PDF membutuhkan paket PyMuPDF.") from exc

        self.close()
        self.path = src
        self._fitz_doc = pymupdf.open(str(src))
        if self._fitz_doc.is_encrypted and self._fitz_doc.needs_pass:
            self.close()
            raise PermissionError("PDF terenkripsi dan memerlukan kata sandi.")
        if self._fitz_doc.page_count < 1:
            self.close()
            raise ValueError("PDF tidak memiliki halaman.")
        self._pdfium_doc = pdfium.PdfDocument(str(src))

        widths: list[float] = []
        heights: list[float] = []
        rotations: list[int] = []
        for index in range(self._fitz_doc.page_count):
            page = self._fitz_doc[index]
            rect = page.rect
            widths.append(float(rect.width))
            heights.append(float(rect.height))
            rotations.append(int(page.rotation or 0) % 360)
        return widths, heights, rotations

    @property
    def page_count(self) -> int:
        return len(self._pdfium_doc) if self._pdfium_doc is not None else 0

    def render_preview(self, page_index: int, zoom: float) -> Image.Image:
        """Render cepat untuk interaksi slider dan navigasi."""
        zoom_key = round(max(0.5, min(2.0, zoom)) * 10) / 10
        key = (page_index, zoom_key)
        cached = self.preview_cache.get(key)
        if cached is not None:
            return cached.preview
        image = self._render(page_index, zoom_key)
        self.preview_cache[key] = PageRenderCache(page_index, zoom_key, image)
        return image

    def render_sharp(self, page_index: int, zoom: float) -> Image.Image:
        """Render tajam setelah zoom berhenti; memakai cache jika ada."""
        zoom_key = round(max(0.5, min(2.0, zoom)), 2)
        key = (page_index, zoom_key)
        cached = self.preview_cache.get(key)
        if cached is not None and cached.sharp is not None:
            return cached.sharp
        image = self._render(page_index, zoom_key * 1.35)
        if cached is None:
            cached = PageRenderCache(page_index, zoom_key, image)
            self.preview_cache[key] = cached
        else:
            cached.sharp = image
        return image

    def render_thumbnail(self, page_index: int, max_width: int = 150) -> Image.Image:
        """Lazy thumbnail semua halaman dengan cache."""
        if page_index in self.thumbnail_cache:
            return self.thumbnail_cache[page_index]
        image = self._render(page_index, 0.55)
        image.thumbnail((max_width, 220), Image.Resampling.LANCZOS)
        self.thumbnail_cache[page_index] = image
        return image

    def _render(self, page_index: int, zoom: float) -> Image.Image:
        if self.path is None or self._pdfium_doc is None:
            raise RuntimeError("PDF belum dibuka.")
        if page_index < 0 or page_index >= len(self._pdfium_doc):
            raise IndexError("Nomor halaman di luar jangkauan.")
        scale = max(0.25, min(4.0, zoom)) * (96.0 / 72.0)
        page = self._pdfium_doc[page_index]
        try:
            bitmap = page.render(scale=scale)
            return bitmap.to_pil().convert("RGBA")
        finally:
            page.close()

    def close(self) -> None:
        """Tutup kedua backend PDF dan bersihkan cache; pemisahan ini penting
        sebelum dokumen baru dibuka agar handle lama tidak tertahan."""
        if self._pdfium_doc is not None:
            try:
                self._pdfium_doc.close()
            except Exception:
                pass
        self._pdfium_doc = None
        if self._fitz_doc is not None:
            try:
                self._fitz_doc.close()
            except Exception:
                pass
        self._fitz_doc = None
        self.preview_cache.clear()
        self.thumbnail_cache.clear()
