# File: app/services/doc_ops_parts/docx_to_pdf.py
from __future__ import annotations

import subprocess
from pathlib import Path

from app.services.docx_fallback import docx_to_pdf_fallback_python
from .common import PAGE_SIZES_PT, find_libreoffice


def docx_to_pdf(
    docx_path: str | Path,
    output_dir: str | Path | None = None,
    page_size: str = "A4",
    margin_pt: float = 51.0,
) -> Path:
    """Konversi file Word (.docx) ke PDF: LibreOffice -> docx2pdf -> fallback Python internal."""
    src = Path(docx_path)
    if not src.exists():
        raise FileNotFoundError(f"File Word tidak ditemukan: {src}")
    if src.suffix.lower() != ".docx":
        raise ValueError("Hanya file .docx yang didukung untuk konversi ke PDF.")

    dest_dir = Path(output_dir) if output_dir else src.parent
    dest_dir.mkdir(parents=True, exist_ok=True)
    expected_pdf = dest_dir / f"{src.stem}.pdf"

    # 1. Prioritas utama: LibreOffice headless (layout paling akurat).
    soffice = find_libreoffice()
    if soffice:
        cmd = [
            soffice,
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(dest_dir),
            str(src),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode == 0 and expected_pdf.exists():
            return expected_pdf

    # 2. Prioritas kedua: docx2pdf (jika Microsoft Word tersedia).
    try:
        from docx2pdf import convert as docx2pdf_convert  # type: ignore[import-not-found]
        docx2pdf_convert(str(src), str(expected_pdf))
        if expected_pdf.exists():
            return expected_pdf
    except Exception:
        pass

    # 3. Fallback mandiri di dalam aplikasi (tanpa aplikasi Office pihak ketiga).
    page_key = page_size.upper()
    size_pt = PAGE_SIZES_PT.get(page_key, PAGE_SIZES_PT["A4"])
    return docx_to_pdf_fallback_python(
        src,
        expected_pdf,
        page_size_pt=size_pt,
        margin_pt=margin_pt,
    )