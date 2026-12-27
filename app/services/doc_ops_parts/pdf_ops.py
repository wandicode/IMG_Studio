# File: app/services/doc_ops_parts/pdf_ops.py
from __future__ import annotations

import tempfile
from pathlib import Path


def pdf_to_docx(
    pdf_path: str | Path,
    output_docx: str | Path,
    render_scan_dpi: int = 150,
    jpeg_quality: int = 88,
) -> Path:
    """Konversi PDF ke DOCX: ekstrak teks per halaman, lalu fallback gambar jika halaman berupa scan."""
    src = Path(pdf_path)
    if not src.exists():
        raise FileNotFoundError(f"File PDF tidak ditemukan: {src}")
    if src.suffix.lower() != ".pdf":
        raise ValueError("Hanya file .pdf yang didukung untuk konversi ke DOCX.")

    try:
        import pypdfium2 as pdfium  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "Konversi PDF -> DOCX membutuhkan paket 'pypdfium2'. Install dengan: pip install pypdfium2"
        ) from exc

    try:
        from docx import Document
        from docx.shared import Inches
    except ImportError as exc:
        raise RuntimeError(
            "Konversi PDF -> DOCX membutuhkan paket 'python-docx'. Install dengan: pip install python-docx"
        ) from exc

    dest = Path(output_docx)
    if dest.suffix.lower() != ".docx":
        dest = dest.with_suffix(".docx")
    dest.parent.mkdir(parents=True, exist_ok=True)

    doc = Document()
    pdf_doc = pdfium.PdfDocument(str(src))
    temp_imgs: list[Path] = []
    scale = max(72, int(render_scan_dpi)) / 72.0
    q = max(30, min(98, int(jpeg_quality)))

    try:
        total = len(pdf_doc)
        for idx in range(total):
            page = pdf_doc[idx]
            text_page = page.get_textpage()
            try:
                raw_text = text_page.get_text_range() or ""
                lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

                if lines:
                    for line in lines:
                        doc.add_paragraph(line)
                else:
                    # Fallback halaman scan: render ke JPG temporer agar konten visual tetap masuk ke DOCX.
                    bitmap = page.render(scale=scale)
                    img = bitmap.to_pil().convert("RGB")
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
                        tmp_path = Path(tmp.name)
                    img.save(tmp_path, format="JPEG", quality=q, optimize=True)
                    temp_imgs.append(tmp_path)
                    doc.add_picture(str(tmp_path), width=Inches(6.2))
            finally:
                text_page.close()
                page.close()

            if idx < total - 1:
                doc.add_page_break()
    finally:
        pdf_doc.close()
        for tmp_path in temp_imgs:
            tmp_path.unlink(missing_ok=True)

    doc.save(str(dest))
    return dest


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