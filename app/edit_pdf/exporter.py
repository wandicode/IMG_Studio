from __future__ import annotations
"""Ekspor penempatan TTD ke PDF menggunakan PyMuPDF."""

import tempfile
from pathlib import Path
from typing import Iterable

from PIL import Image

from app.edit_pdf.models import SignatureItem


class PdfExporter:
    """Ekspor penempatan TTD ke PDF baru menggunakan PyMuPDF."""

    def export(
        self,
        source_pdf: str | Path,
        output_pdf: str | Path,
        items: Iterable[SignatureItem],
        page_widths: list[float],
        page_heights: list[float],
        page_rotations: list[int],
    ) -> Path:
        """Sisipkan PNG transparan ke koordinat asli PDF tanpa mengubah sumber."""
        src = Path(source_pdf)
        dest = Path(output_pdf)
        if not src.exists():
            raise FileNotFoundError(f"File PDF tidak ditemukan: {src}")
        if src.resolve() == dest.resolve():
            raise ValueError("File hasil harus berbeda dari file PDF sumber.")
        if dest.suffix.lower() != ".pdf":
            dest = dest.with_suffix(".pdf")

        try:
            import pymupdf
        except ImportError as exc:
            raise RuntimeError("Ekspor PDF membutuhkan paket PyMuPDF.") from exc

        doc = pymupdf.open(str(src))
        temp_files: list[Path] = []
        try:
            if doc.is_encrypted and doc.needs_pass:
                raise PermissionError("PDF terenkripsi dan memerlukan kata sandi.")

            for item in items:
                # Rasio tetap dihitung terhadap halaman asli; konversi ke poin
                # dilakukan di sini agar zoom/viewport UI tidak memengaruhi hasil.
                if item.page_index < 0 or item.page_index >= doc.page_count:
                    continue
                image_path = Path(item.image_path)
                if not image_path.exists():
                    raise FileNotFoundError(f"PNG TTD tidak ditemukan: {image_path}")

                with Image.open(image_path) as source_image:
                    rgba = source_image.convert("RGBA")
                    if item.rotation:
                        rgba = rgba.rotate(
                            -item.rotation,
                            resample=Image.Resampling.BICUBIC,
                            expand=True,
                        )
                    if item.opacity < 1.0:
                        alpha = rgba.getchannel("A").point(
                            lambda value: int(value * item.opacity)
                        )
                        rgba.putalpha(alpha)
                    temp = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
                    temp_path = Path(temp.name)
                    temp.close()
                    rgba.save(temp_path, format="PNG", optimize=True)
                    temp_files.append(temp_path)

                page = doc[item.page_index]
                rect = page.rect
                width_pt = float(rect.width)
                height_pt = float(rect.height)
                if width_pt <= 0 and item.page_index < len(page_widths):
                    width_pt = page_widths[item.page_index]
                if height_pt <= 0 and item.page_index < len(page_heights):
                    height_pt = page_heights[item.page_index]
                rotation = int(page.rotation or page_rotations[item.page_index]) % 360

                if rotation == 90:
                    box_x0 = item.y_ratio * width_pt
                    box_y0 = (1.0 - item.x_ratio - item.w_ratio) * height_pt
                    box_w = item.h_ratio * width_pt
                    box_h = item.w_ratio * height_pt
                elif rotation == 180:
                    box_x0 = (1.0 - item.x_ratio - item.w_ratio) * width_pt
                    box_y0 = (1.0 - item.y_ratio - item.h_ratio) * height_pt
                    box_w = item.w_ratio * width_pt
                    box_h = item.h_ratio * height_pt
                elif rotation == 270:
                    box_x0 = (1.0 - item.y_ratio - item.h_ratio) * width_pt
                    box_y0 = item.x_ratio * height_pt
                    box_w = item.h_ratio * width_pt
                    box_h = item.w_ratio * height_pt
                else:
                    box_x0 = item.x_ratio * width_pt
                    box_y0 = item.y_ratio * height_pt
                    box_w = item.w_ratio * width_pt
                    box_h = item.h_ratio * height_pt

                image_aspect = max(0.01, rgba.width / max(1, rgba.height))
                box_aspect = box_w / max(0.01, box_h)
                if box_aspect > image_aspect:
                    fitted_w = box_h * image_aspect
                    fitted_h = box_h
                else:
                    fitted_w = box_w
                    fitted_h = box_w / image_aspect
                fitted_x0 = box_x0 + (box_w - fitted_w) / 2.0
                fitted_y0 = box_y0 + (box_h - fitted_h) / 2.0
                insert_rect = pymupdf.Rect(
                    fitted_x0,
                    fitted_y0,
                    fitted_x0 + fitted_w,
                    fitted_y0 + fitted_h,
                )
                page.insert_image(
                    insert_rect,
                    filename=str(temp_path),
                    keep_proportion=False,
                    overlay=True,
                )

            dest.parent.mkdir(parents=True, exist_ok=True)
            doc.save(str(dest), garbage=4, deflate=True)
            return dest
        finally:
            doc.close()
            # PNG sementara dihapus meski salah satu gambar gagal diekspor,
            # sehingga cache/berkas sementara tidak tertinggal.
            for temp_path in temp_files:
                temp_path.unlink(missing_ok=True)
