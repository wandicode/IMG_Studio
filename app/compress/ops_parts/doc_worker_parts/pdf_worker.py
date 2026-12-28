# File: app/compress/ops_parts/doc_worker_parts/pdf_worker.py
from __future__ import annotations
"""Worker kompresi PDF struktural, stream internal, dan raster."""

import io
import tempfile
from pathlib import Path
from PIL import Image


def _structural_pdf_candidate(src: Path, target_bytes: int) -> tuple[bytes, str] | None:
    """Re-save PDF secara struktural; diprioritaskan karena mempertahankan teks dan vektor dengan risiko visual paling rendah."""
    try:
        import pymupdf
    except ImportError:
        return None

    try:
        doc = pymupdf.open(str(src))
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
            data = buf.getvalue()
            if len(data) < src.stat().st_size:
                return data, "struktur PDF"
        finally:
            doc.close()
    except Exception:
        return None
    return None


def _internal_image_pdf_candidate(src: Path, quality: int) -> tuple[bytes, str] | None:
    """Rekompres stream gambar internal; dipakai sebelum raster agar halaman teks dan layout tetap utuh."""
    try:
        import pymupdf
    except ImportError:
        return None

    doc = pymupdf.open(str(src))
    temp_files: list[Path] = []
    try:
        changed = False
        for page_index in range(doc.page_count):
            page = doc[page_index]
            seen: set[int] = set()
            for image_info in page.get_images(full=True):
                xref = int(image_info[0])
                if xref in seen:
                    continue
                seen.add(xref)
                try:
                    extracted = doc.extract_image(xref)
                    image_bytes = extracted.get("image")
                    if not image_bytes:
                        continue
                    source_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
                    with io.BytesIO() as image_buf:
                        source_image.save(
                            image_buf,
                            format="JPEG",
                            quality=max(35, min(90, quality)),
                            optimize=True,
                        )
                        recompressed = image_buf.getvalue()
                    if len(recompressed) >= len(image_bytes):
                        continue
                    temp = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
                    temp_path = Path(temp.name)
                    temp.close()
                    temp_path.write_bytes(recompressed)
                    temp_files.append(temp_path)
                    page.replace_image(xref, filename=str(temp_path))
                    changed = True
                except Exception:
                    continue

        if not changed:
            return None
        buf = io.BytesIO()
        doc.save(
            buf,
            garbage=4,
            deflate=True,
            deflate_images=True,
            deflate_fonts=True,
            clean=True,
        )
        data = buf.getvalue()
        if len(data) < src.stat().st_size:
            return data, f"stream/gambar internal q={quality}"
        return None
    except Exception:
        return None
    finally:
        doc.close()
        # Berkas JPEG sementara hanya media pengganti stream; cleanup di sini
        # mencegah folder sumber atau folder output kotor setelah proses.
        for temp_path in temp_files:
            temp_path.unlink(missing_ok=True)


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
    """Kompres PDF dengan urutan risiko: struktural, stream gambar internal, lalu raster sebagai fallback terakhir."""
    original_size = src.stat().st_size
    reasons: list[str] = []

    structural = _structural_pdf_candidate(src, target_bytes)
    if structural is not None:
        data, note = structural
        if len(data) <= target_bytes:
            return data, note
        if len(data) >= original_size:
            reasons.append("struktur dilewati: kandidat tidak lebih kecil dari sumber")
        else:
            reasons.append(
                f"struktur dilewati: kandidat {len(data) // 1024} KB masih di atas target"
            )
    else:
        reasons.append("struktur dilewati: tidak ada kandidat valid lebih kecil")

    internal = _internal_image_pdf_candidate(src, quality=72)
    if internal is not None:
        data, note = internal
        if len(data) <= target_bytes:
            return data, note
        if len(data) >= original_size:
            reasons.append("gambar internal dilewati: kandidat tidak lebih kecil dari sumber")
        else:
            reasons.append(
                f"gambar internal dilewati: kandidat {len(data) // 1024} KB masih di atas target"
            )
    else:
        reasons.append("gambar internal dilewati: tidak ada stream gambar layak dikompres")

    best_bytes = structural[0] if structural is not None else None
    best_note = structural[1] if structural is not None else ""
    best_non_raster: tuple[bytes, str] | None = None
    if structural is not None:
        best_non_raster = structural
    if internal is not None:
        candidate, candidate_note = internal
        if best_bytes is None or len(candidate) < len(best_bytes):
            best_bytes = candidate
            best_note = candidate_note
        if best_non_raster is None or len(candidate) < len(best_non_raster[0]):
            best_non_raster = (candidate, candidate_note)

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
                if (
                    best_non_raster is not None
                    and len(best_non_raster[0]) < original_size
                    and len(best_non_raster[0]) <= int(len(data) * 1.15)
                ):
                    non_raster_data, non_raster_note = best_non_raster
                    return (
                        non_raster_data,
                        "; ".join(reasons + [f"{non_raster_note} dipertahankan"]),
                    )
                return data, "; ".join(reasons + [note])

        assert best_bytes is not None
        winner = best_bytes
        winner_note = best_note
        if best_non_raster is not None:
            non_raster_data, non_raster_note = best_non_raster
            if len(non_raster_data) < len(winner) or (
                len(non_raster_data) <= int(len(winner) * 1.15)
            ):
                winner = non_raster_data
                winner_note = f"{non_raster_note} dipertahankan"
        # Ops pemanggil memutuskan apakah kandidat lebih kecil dan aman ditulis.
        return winner, "; ".join(reasons + [winner_note])
    finally:
        # Cache raster hanya hidup selama satu percobaan; menutup setiap gambar
        # di sini mencegah penggunaan memori besar menumpuk lintas banyak DPI.
        for pages in rendered_cache.values():
            for im in pages:
                try:
                    im.close()
                except Exception:
                    pass