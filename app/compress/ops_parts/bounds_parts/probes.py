# File: app/compress/ops_parts/bounds_parts/probes.py
from __future__ import annotations
"""Probes ukuran dan lantai kompresi yang dijalankan sebelum proses."""

import io
import zipfile
from pathlib import Path
from PIL import Image, ImageOps


def inspect_docx_entries(path: Path) -> tuple[int, int, int, int]:
    """Hitung ukuran & jumlah aset media (word/media/) dan font tersemat (word/fonts/)."""
    total_media = 0
    media_count = 0
    total_fonts = 0
    fonts_count = 0

    try:
        # Baca metadata ZIP secara read-only agar tidak memodifikasi struktur DOCX.
        with zipfile.ZipFile(path, "r") as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                low = info.filename.lower()
                if low.startswith("word/media/"):
                    total_media += info.file_size
                    media_count += 1
                elif low.startswith("word/fonts/"):
                    # Font tersemat sering menjadi faktor pembatas utama kompresi DOCX.
                    total_fonts += info.file_size
                    fonts_count += 1
    except Exception:
        return 0, 0, 0, 0

    return total_media, media_count, total_fonts, fonts_count


def inspect_pdf_meta(path: Path) -> tuple[int, bool]:
    """Ambil jumlah halaman PDF dan indikasi apakah dokumen memiliki teks (bukan scan murni)."""
    page_count = 0
    has_text = False

    try:
        import pypdfium2 as pdfium  # type: ignore[import-not-found]

        doc = pdfium.PdfDocument(str(path))
        try:
            page_count = len(doc)
            # Cek maksimal 5 halaman awal saja agar inspeksi tetap cepat.
            for i in range(min(page_count, 5)):
                page = doc[i]
                try:
                    textpage = page.get_textpage()
                    try:
                        txt = (textpage.get_text_range() or "").strip()
                        if len(txt) >= 20:
                            has_text = True
                            break
                    finally:
                        textpage.close()
                finally:
                    page.close()
        finally:
            doc.close()
    except Exception:
        pass

    return page_count, has_text


def probe_image_floor_bytes(path: Path, fmt: str) -> int | None:
    """Ukur estimasi batas bawah gambar dengan skala kecil & kualitas rendah."""
    try:
        with Image.open(path) as raw:
            # Hormati orientasi EXIF sebelum menghitung dimensi probe.
            base = ImageOps.exif_transpose(raw)

        w, h = base.size
        nw = max(120, int(round(w * 0.36)))
        nh = max(120, int(round(h * 0.36)))
        work = base.resize((nw, nh), Image.Resampling.LANCZOS)

        buf = io.BytesIO()
        fmt_u = fmt.upper()
        if fmt_u in ("JPG", "JPEG"):
            # Ratakan alpha ke latar putih karena JPEG tidak mendukung transparansi.
            if work.mode in ("RGBA", "LA") or (work.mode == "P" and "transparency" in work.info):
                rgba = work.convert("RGBA")
                bg = Image.new("RGB", rgba.size, (255, 255, 255))
                bg.paste(rgba, mask=rgba.split()[3])
                rgb = bg
            else:
                rgb = work.convert("RGB")
            rgb.save(buf, format="JPEG", quality=35, optimize=True)
        elif fmt_u == "WEBP":
            work.convert("RGBA").save(buf, format="WEBP", quality=35, method=4)
        else:
            # Kuantisasi palet dipakai untuk memperkirakan lantai ukuran PNG non-foto.
            rgba = work.convert("RGBA")
            quant = rgba.convert("RGB").quantize(colors=89, method=Image.Quantize.FASTOCTREE)
            quant.save(buf, format="PNG", optimize=True)

        return len(buf.getvalue())
    except Exception:
        return None


def probe_pdf_structural_bytes(path: Path) -> int | None:
    """Probe kompresi struktural PDF tanpa meraster halaman."""
    try:
        import pymupdf

        doc = pymupdf.open(str(path))
        buf = io.BytesIO()
        try:
            for page in doc:
                try:
                    page.clean_contents()
                except Exception:
                    continue
            doc.save(
                buf,
                garbage=4,
                deflate=True,
                deflate_images=True,
                deflate_fonts=True,
                clean=True,
            )
            candidate = len(buf.getvalue())
            return candidate if candidate < path.stat().st_size else None
        finally:
            doc.close()
    except Exception:
        return None


def probe_pdf_raster_floor_bytes(path: Path, page_count: int) -> int | None:
    """Ukur batas bawah PDF dengan rasterisasi 64 DPI untuk dokumen pendek/menengah."""
    # Batasi probe ke <= 12 halaman agar tidak memblokir thread inspeksi terlalu lama.
    if page_count <= 0 or page_count > 12:
        return None

    try:
        import pypdfium2 as pdfium  # type: ignore[import-not-found]

        doc = pdfium.PdfDocument(str(path))
        try:
            scale = 64.0 / 72.0
            pages: list[Image.Image] = []
            try:
                for i in range(len(doc)):
                    page = doc[i]
                    try:
                        pages.append(page.render(scale=scale).to_pil().convert("RGB"))
                    finally:
                        page.close()

                buf = io.BytesIO()
                first, rest = pages[0], pages[1:]
                first.save(
                    buf,
                    format="PDF",
                    resolution=64.0,
                    save_all=bool(rest),
                    append_images=rest,
                    quality=40,
                )
                return len(buf.getvalue())
            finally:
                # Tutup semua PIL Image hasil render untuk mencegah kebocoran memori.
                for p in pages:
                    p.close()
        finally:
            doc.close()
    except Exception:
        return None