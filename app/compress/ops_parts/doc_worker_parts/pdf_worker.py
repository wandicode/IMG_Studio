# File: app/compress/ops_parts/doc_worker_parts/pdf_worker.py
from __future__ import annotations

import io
from pathlib import Path
from PIL import Image


def _render_pdf_pages_to_images(src: Path, dpi: float) -> list[Image.Image]:
    """Render seluruh halaman PDF ke list PIL Image RGB pada DPI tertentu."""
    import pypdfium2 as pdfium  # type: ignore[import-not-found]

    doc = pdfium.PdfDocument(str(src))
    # Standar ukuran halaman PDF adalah 72 DPI, jadi faktor skala dihitung dari rasio ini.
    scale = dpi / 72.0
    pages: list[Image.Image] = []
    try:
        for i in range(len(doc)):
            page = doc[i]
            try:
                pages.append(page.render(scale=scale).to_pil().convert("RGB"))
            finally:
                # Tutup handle halaman segera agar memori native PDFium tidak menumpuk.
                page.close()
    finally:
        doc.close()
    return pages


def _encode_images_to_pdf_bytes(
    pages: list[Image.Image],
    dpi: float,
    quality: int,
) -> bytes:
    """Encode list PIL Image menjadi bytes PDF multi-halaman."""
    if not pages:
        raise ValueError("PDF tidak memiliki halaman yang dapat di-render.")

    buf = io.BytesIO()
    first, rest = pages[0], pages[1:]
    # Simpan halaman pertama sebagai base lalu gabungkan sisa halaman bila ada.
    first.save(
        buf,
        format="PDF",
        resolution=dpi,
        save_all=bool(rest),
        append_images=rest,
        quality=quality,
    )
    return buf.getvalue()


def compress_pdf_to_target(
    src: Path,
    dest: Path,
    target_bytes: int,
) -> tuple[bytes, str]:
    """Kompres PDF secara bertahap (best-effort) menggunakan rasterisasi terukur."""
    steps: list[tuple[float, int]] = [
        (140.0, 82),
        (130.0, 80),
        (120.0, 75),
        (110.0, 70),
        (96.0, 62),
        (82.0, 52),
        (72.0, 46),
        (64.0, 40),
    ]

    # Cache hasil render per DPI supaya ganti quality tidak perlu render ulang dari awal.
    rendered_cache: dict[float, list[Image.Image]] = {}
    best_bytes: bytes | None = None
    best_note = ""

    try:
        for dpi, quality in steps:
            if dpi not in rendered_cache:
                rendered_cache[dpi] = _render_pdf_pages_to_images(src, dpi=dpi)
            pages = rendered_cache[dpi]
            data = _encode_images_to_pdf_bytes(pages, dpi=dpi, quality=quality)

            note = f"raster {int(dpi)}dpi q={quality}"
            if best_bytes is None or len(data) < len(best_bytes):
                best_bytes = data
                best_note = note

            # Hentikan iterasi lebih awal begitu ukuran sudah memenuhi target.
            if len(data) <= target_bytes:
                dest.write_bytes(data)
                return data, note

        assert best_bytes is not None
        # Fallback best-effort: tulis kandidat terkecil bila target fisik tidak tercapai.
        dest.write_bytes(best_bytes)
        return best_bytes, best_note
    finally:
        # Bersihkan seluruh PIL Image di cache untuk mencegah kebocoran memori.
        for pages in rendered_cache.values():
            for im in pages:
                try:
                    im.close()
                except Exception:
                    pass