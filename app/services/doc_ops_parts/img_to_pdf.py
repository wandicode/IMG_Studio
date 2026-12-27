# File: app/services/doc_ops_parts/img_to_pdf.py
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageOps

from .common import PAGE_SIZES_PT


def images_to_pdf(
    image_paths: list[str | Path],
    output_pdf: str | Path,
    page_size: str = "A4",
    margin_pt: float = 24.0,
    landscape_auto: bool = True,
    jpeg_quality: int = 88,
) -> Path:
    """Menggabungkan satu atau beberapa gambar (JPG/PNG/WEBP) menjadi satu file PDF."""
    if not image_paths:
        raise ValueError("Daftar file gambar kosong.")

    dest = Path(output_pdf)
    dest.parent.mkdir(parents=True, exist_ok=True)

    page_key = page_size.upper()
    if page_key not in PAGE_SIZES_PT:
        raise ValueError(f"Ukuran halaman tidak didukung: {page_size}")

    base_w, base_h = PAGE_SIZES_PT[page_key]
    q = max(30, min(98, int(jpeg_quality)))
    margin = max(0.0, float(margin_pt))

    pages: list[Image.Image] = []

    try:
        for raw_path in image_paths:
            src = Path(raw_path)
            with Image.open(src) as raw_img:
                # Ambil frame pertama jika sumber WEBP/gambar multi-frame agar tidak gagal saat konversi.
                if getattr(raw_img, "is_animated", False):
                    raw_img.seek(0)

                # Normalisasi rotasi EXIF sebelum menghitung rasio lebar/tinggi dan auto-landscape.
                img = ImageOps.exif_transpose(raw_img)

                # Ratakan transparansi (PNG/WEBP) ke latar putih agar aman di-embed ke PDF.
                if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
                    rgba = img.convert("RGBA")
                    bg = Image.new("RGB", rgba.size, (255, 255, 255))
                    bg.paste(rgba, mask=rgba.split()[3])
                    rgb = bg
                else:
                    rgb = img.convert("RGB")

            img_w, img_h = rgb.size
            pw, ph = base_w, base_h
            if landscape_auto and img_w > img_h and pw < ph:
                pw, ph = ph, pw

            avail_w = max(72.0, pw - (margin * 2))
            avail_h = max(72.0, ph - (margin * 2))

            # Skala proporsional ke kanvas 150 DPI untuk menjaga ketajaman teks/dokumen.
            scale = min(avail_w / img_w, avail_h / img_h)
            target_px_w = max(1, int(round(img_w * scale * (150.0 / 72.0))))
            target_px_h = max(1, int(round(img_h * scale * (150.0 / 72.0))))

            canvas_px_w = max(1, int(round(pw * (150.0 / 72.0))))
            canvas_px_h = max(1, int(round(ph * (150.0 / 72.0))))

            resized = rgb.resize((target_px_w, target_px_h), Image.Resampling.LANCZOS)
            page = Image.new("RGB", (canvas_px_w, canvas_px_h), (255, 255, 255))
            offset_x = (canvas_px_w - target_px_w) // 2
            offset_y = (canvas_px_h - target_px_h) // 2
            page.paste(resized, (offset_x, offset_y))
            pages.append(page)

        first, rest = pages[0], pages[1:]
        first.save(
            dest,
            format="PDF",
            resolution=150.0,
            save_all=bool(rest),
            append_images=rest,
            quality=q,
        )
    finally:
        # Tutup seluruh objek Image di memori agar file handle tidak terkunci.
        for p in pages:
            p.close()

    return dest