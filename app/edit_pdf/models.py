from __future__ import annotations
"""Model state dan helper normalisasi koordinat Edit PDF."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from PIL import Image


def clamp_ratio(value: float) -> float:
    """Batasi koordinat normalisasi agar tetap berada di rentang 0-1."""
    return max(0.0, min(1.0, float(value)))


@dataclass(slots=True)
class SignatureItem:
    """Satu penempatan TTD pada satu halaman PDF."""

    item_id: str
    page_index: int
    image_path: str
    x_ratio: float = 0.0
    y_ratio: float = 0.0
    w_ratio: float = 0.20
    h_ratio: float = 0.10
    rotation: int = 0
    opacity: float = 1.0

    def __post_init__(self) -> None:
        self.x_ratio = clamp_ratio(self.x_ratio)
        self.y_ratio = clamp_ratio(self.y_ratio)
        self.w_ratio = max(0.02, clamp_ratio(self.w_ratio))
        self.h_ratio = max(0.02, clamp_ratio(self.h_ratio))
        self.w_ratio = min(self.w_ratio, 1.0 - self.x_ratio)
        self.h_ratio = min(self.h_ratio, 1.0 - self.y_ratio)
        self.rotation = int(self.rotation) % 360
        self.opacity = max(0.0, min(1.0, float(self.opacity)))


@dataclass(slots=True)
class PageRenderCache:
    """Gambar render untuk satu halaman pada level zoom tertentu."""

    page_index: int
    zoom: float
    preview: object
    sharp: Optional[object] = None


@dataclass(slots=True)
class EditorState:
    """State utama editor PDF."""

    pdf_path: Optional[Path] = None
    page_count: int = 0
    page_widths: list[float] = field(default_factory=list)
    page_heights: list[float] = field(default_factory=list)
    page_rotations: list[int] = field(default_factory=list)
    current_page: int = 0
    zoom: float = 1.0
    items: list[SignatureItem] = field(default_factory=list)
    active_item_id: Optional[str] = None


def normalize_signature_rect(
    x: float,
    y: float,
    width: float,
    height: float,
) -> tuple[float, float, float, float]:
    """Normalisasi koordinat dan ukuran item ke rasio kanvas halaman."""
    x_ratio = clamp_ratio(x)
    y_ratio = clamp_ratio(y)
    w_ratio = max(0.02, clamp_ratio(width))
    h_ratio = max(0.02, clamp_ratio(height))
    w_ratio = min(w_ratio, 1.0 - x_ratio)
    h_ratio = min(h_ratio, 1.0 - y_ratio)
    return x_ratio, y_ratio, w_ratio, h_ratio


def signature_pixel_size(
    image_path: str | Path,
    width_px: float,
    page_width_px: float,
    page_height_px: float,
) -> tuple[float, float, float, float]:
    """Hitung ukuran TTD proporsional dan rasio relatif halaman PDF."""
    with Image.open(image_path) as image:
        image_aspect = image.width / max(1, image.height)
    target_width = max(8.0, float(width_px))
    target_height = target_width / max(0.01, image_aspect)
    w_ratio = target_width / max(1.0, page_width_px)
    h_ratio = target_height / max(1.0, page_height_px)
    return target_width, target_height, w_ratio, h_ratio


def validate_png(path: str | Path) -> Path:
    """Validasi PNG TTD agar tidak kosong atau rusak."""
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"File PNG tidak ditemukan: {source}")
    if source.suffix.lower() != ".png":
        raise ValueError("Hanya file PNG yang didukung untuk TTD.")
    try:
        with Image.open(source) as image:
            image.load()
            if image.width < 1 or image.height < 1:
                raise ValueError("PNG TTD memiliki ukuran tidak valid.")
    except Exception as exc:
        if isinstance(exc, (FileNotFoundError, ValueError)):
            raise
        raise ValueError(f"Gagal membaca PNG TTD: {exc}") from exc
    return source
