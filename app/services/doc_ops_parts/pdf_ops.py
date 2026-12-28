# File: app/services/doc_ops_parts/pdf_ops.py
from __future__ import annotations
"""Konversi PDF ke DOCX atau gambar beserta ekstraksi koordinat."""

import tempfile
from pathlib import Path
import logging
import warnings
from dataclasses import dataclass, field


logger = logging.getLogger(__name__)


@dataclass(slots=True)
class PdfToDocxResult:
    """Hasil konversi PDF ke DOCX beserta engine yang dipakai."""

    output_path: Path
    engine: str
    attempts: list[str] = field(default_factory=list)

    @property
    def summary(self) -> str:
        detail = " | ".join(self.attempts) if self.attempts else ""
        return f"{self.engine} berhasil" + (f" ({detail})" if detail else "")


def _clean_line(text: str) -> str:
    """Rapikan spasi tanpa menghapus bullet atau tanda baca."""
    text = text.replace("\u00ad", "")
    text = " ".join(text.split())
    text = text.replace(" • ", "• ")
    text = text.replace(" •", "•")
    return text.strip()


def _line_from_spans(spans: list[dict]) -> str:
    """Gabungkan span berdasarkan posisi X agar kata tidak melekat."""
    spans = sorted(spans, key=lambda span: float(span.get("bbox", (0, 0, 0, 0))[0]))
    parts: list[str] = []
    previous_right: float | None = None
    previous_text = ""
    for span in spans:
        raw = _clean_line(str(span.get("text", "")))
        if not raw:
            continue
        bbox = span.get("bbox", (0, 0, 0, 0))
        left = float(bbox[0])
        gap = left - previous_right if previous_right is not None else 0.0
        size = max(6.0, float(span.get("size", 10.0)))
        if parts:
            needs_space = gap > max(1.2, size * 0.18)
            if previous_text and previous_text[-1].isalnum() and raw[0].isalnum():
                needs_space = needs_space or gap > 0.5
            if raw.startswith(("•", "▪", "-", "–")):
                needs_space = False
            if needs_space:
                parts.append(" ")
        parts.append(raw)
        previous_right = float(bbox[2])
        previous_text = raw
    return _clean_line("".join(parts))


def _extract_text_blocks(page) -> list[str]:
    """Ekstrak teks per baris berdasarkan koordinat blok/line/span."""
    page_dict = page.get_text("dict")
    blocks = page_dict.get("blocks", [])
    positioned: list[tuple[float, float, list[dict]]] = []
    for block in blocks:
        if block.get("type") != 0:
            continue
        lines = block.get("lines", [])
        for line in lines:
            spans = line.get("spans", [])
            if not spans:
                continue
            bbox = line.get("bbox", (0, 0, 0, 0))
            positioned.append((float(bbox[1]), float(bbox[0]), spans))

    positioned.sort(key=lambda entry: (round(entry[0], 1), entry[1]))
    lines: list[str] = []
    previous_y: float | None = None
    for y0, _x0, spans in positioned:
        line = _line_from_spans(spans)
        if not line:
            continue
        if previous_y is not None and y0 - previous_y > 16:
            if lines:
                lines.append("")
        lines.append(line)
        previous_y = y0
    return lines


def pdf_to_docx(
    pdf_path: str | Path,
    output_docx: str | Path,
    render_scan_dpi: int = 150,
    jpeg_quality: int = 88,
) -> Path:
    """Konversi PDF ke DOCX: pdf2docx utama, fallback PyMuPDF berbasis koordinat."""
    return pdf_to_docx_with_result(
        pdf_path,
        output_docx,
        render_scan_dpi,
        jpeg_quality,
    ).output_path


def pdf_to_docx_with_result(
    pdf_path: str | Path,
    output_docx: str | Path,
    render_scan_dpi: int = 150,
    jpeg_quality: int = 88,
) -> PdfToDocxResult:
    """Konversi PDF ke DOCX dengan jalur utama layout-aware; detail kegagalan
    dipertahankan untuk log, bukan untuk diteruskan sebagai pesan utama UI."""
    src = Path(pdf_path)
    if not src.exists():
        raise FileNotFoundError(f"File PDF tidak ditemukan: {src}")
    if src.suffix.lower() != ".pdf":
        raise ValueError("Hanya file .pdf yang didukung untuk konversi ke DOCX.")

    dest = Path(output_docx)
    if dest.suffix.lower() != ".docx":
        dest = dest.with_suffix(".docx")
    dest.parent.mkdir(parents=True, exist_ok=True)
    attempts: list[str] = []

    try:
        warnings.filterwarnings(
            "ignore",
            message="The `fitz` API is deprecated",
            category=FutureWarning,
        )
        from pdf2docx import Converter
        converter = Converter(str(src))
        try:
            converter.convert(str(dest), start=0, end=None)
            converter.close()
        except Exception as exc:
            try:
                converter.close()
            except Exception:
                logger.debug("pdf2docx close failed", exc_info=True)
            raise RuntimeError(f"{type(exc).__name__}: {exc}") from exc
        if not dest.exists():
            raise RuntimeError("pdf2docx selesai tetapi DOCX tidak ditemukan.")
        attempts.append("pdf2docx berhasil")
        logger.info("PDF->DOCX: pdf2docx berhasil: %s", dest)
        return PdfToDocxResult(dest, "pdf2docx", attempts)
    except ImportError as exc:
        attempts.append(f"pdf2docx gagal: paket tidak tersedia: {exc}")
        logger.warning("PDF->DOCX: pdf2docx tidak tersedia")
    except Exception as exc:
        attempts.append(f"pdf2docx gagal: {type(exc).__name__}: {exc}")
        logger.warning("PDF->DOCX: pdf2docx gagal: %s", exc)

    try:
        output = _fallback_pdf_to_docx(
            src,
            dest,
            render_scan_dpi,
            jpeg_quality,
        )
        attempts.append("fallback PyMuPDF berhasil")
        logger.info("PDF->DOCX: fallback PyMuPDF berhasil: %s", output)
        return PdfToDocxResult(output, "fallback PyMuPDF", attempts)
    except Exception as exc:
        attempts.append(f"fallback PyMuPDF gagal: {type(exc).__name__}: {exc}")
        logger.exception("PDF->DOCX: semua jalur gagal untuk %s", src)
        raise RuntimeError(
            "Konversi PDF -> DOCX gagal.\n" + "\n".join(attempts)
        ) from exc


def _fallback_pdf_to_docx(
    src: Path,
    dest: Path,
    render_scan_dpi: int,
    jpeg_quality: int,
) -> Path:
    """Fallback PyMuPDF: teks terpisah menurut posisi + gambar halaman."""
    try:
        import pymupdf
    except ImportError as exc:
        raise RuntimeError(
            "Fallback PDF -> DOCX membutuhkan paket PyMuPDF."
        ) from exc

    try:
        from docx import Document
        from docx.shared import Inches
    except ImportError as exc:
        raise RuntimeError(
            "Fallback PDF -> DOCX membutuhkan paket python-docx."
        ) from exc

    pdf_doc = pymupdf.open(str(src))
    doc = Document()
    temp_imgs: list[Path] = []
    q = max(30, min(98, int(jpeg_quality)))
    dpi = max(72, int(render_scan_dpi))

    try:
        if pdf_doc.page_count < 1:
            raise RuntimeError("PDF tidak memiliki halaman.")

        for page_index in range(pdf_doc.page_count):
            page = pdf_doc[page_index]
            lines = _extract_text_blocks(page)

            if lines:
                previous_blank = False
                for line in lines:
                    if not line:
                        if not previous_blank:
                            doc.add_paragraph("")
                        previous_blank = True
                        continue
                    previous_blank = False
                    if line.startswith(("•", "▪", "-", "–")):
                        doc.add_paragraph(line, style="List Bullet")
                    else:
                        doc.add_paragraph(line)
            else:
                pix = page.get_pixmap(dpi=dpi, alpha=False)
                with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
                    tmp_path = Path(tmp.name)
                pix.save(str(tmp_path), jpg_quality=q)
                temp_imgs.append(tmp_path)
                doc.add_picture(str(tmp_path), width=Inches(6.2))

            page_images_added = 0
            for image_info in page.get_images(full=True):
                xref = int(image_info[0])
                rects = page.get_image_rects(xref)
                if not rects:
                    continue
                try:
                    extracted = pdf_doc.extract_image(xref)
                    image_bytes = extracted.get("image")
                    if not image_bytes:
                        continue
                    ext = str(extracted.get("ext", "png")).lower()
                    if ext not in {"png", "jpg", "jpeg", "webp"}:
                        ext = "png"
                    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{ext}") as tmp:
                        tmp.write(image_bytes)
                        tmp_path = Path(tmp.name)
                    temp_imgs.append(tmp_path)
                    doc.add_picture(str(tmp_path), width=Inches(6.2))
                    page_images_added += 1
                except Exception as exc:
                    logger.warning(
                        "PDF->DOCX: gagal mengekstrak gambar halaman %s xref=%s: %s",
                        page_index + 1,
                        xref,
                        exc,
                    )

            if page_index + 1 < pdf_doc.page_count:
                doc.add_page_break()

        doc.save(str(dest))
        if not dest.exists():
            raise RuntimeError("Fallback PyMuPDF selesai tetapi DOCX tidak ditemukan.")
        return dest
    finally:
        pdf_doc.close()
        for tmp_path in temp_imgs:
            tmp_path.unlink(missing_ok=True)


def pdf_to_images(
    pdf_path: str | Path,
    output_dir: str | Path,
    fmt: str = "JPG",
    dpi: int = 150,
    quality: int = 88,
    webp_method: int = 4,
) -> list[Path]:
    """Render setiap halaman PDF menjadi JPG atau WEBP (membutuhkan pypdfium2)."""
    src = Path(pdf_path)
    if not src.exists():
        raise FileNotFoundError(f"File PDF tidak ditemukan: {src}")

    # Validasi ketat format output: hanya JPG/JPEG atau WEBP.
    fmt_upper = fmt.strip().upper()
    if fmt_upper in ("JPG", "JPEG"):
        ext = "jpg"
        pil_fmt = "JPEG"
    elif fmt_upper == "WEBP":
        ext = "webp"
        pil_fmt = "WEBP"
    else:
        raise ValueError(
            f"Format output render PDF tidak didukung: {fmt} (gunakan JPG atau WEBP)."
        )

    try:
        import pypdfium2 as pdfium  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "Render PDF -> Gambar membutuhkan paket 'pypdfium2'. Install dengan: pip install pypdfium2"
        ) from exc

    dest_dir = Path(output_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)

    q = max(30, min(98, int(quality)))
    scale = max(72, int(dpi)) / 72.0

    saved_paths: list[Path] = []
    doc = pdfium.PdfDocument(str(src))
    try:
        total = len(doc)
        # Zero-padding dinamis minimal 3 digit agar urutan halaman di File Explorer konsisten.
        pad = max(3, len(str(total)))
        for idx in range(total):
            page = doc[idx]
            try:
                bitmap = page.render(scale=scale)
                img = bitmap.to_pil()
                out_file = dest_dir / f"{src.stem}_hal_{idx + 1:0{pad}d}.{ext}"

                if pil_fmt == "JPEG":
                    rgb = img.convert("RGB")
                    rgb.save(out_file, format="JPEG", quality=q, optimize=True)
                else:
                    save_img = img.convert("RGB") if img.mode not in ("RGB", "RGBA") else img
                    save_img.save(
                        out_file,
                        format="WEBP",
                        quality=q,
                        method=max(0, min(6, int(webp_method))),
                    )
                saved_paths.append(out_file)
            finally:
                page.close()
    finally:
        doc.close()

    return saved_paths