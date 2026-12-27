# File: app/services/doc_ops_parts/excel_to_pdf.py
from __future__ import annotations

import csv
import subprocess
import tempfile
from pathlib import Path

from .common import EXCEL_EXTS, PAGE_SIZES_PT, find_libreoffice


def _excel_fallback_python(
    src: Path,
    dest: Path,
    page_size_pt: tuple[float, float],
    margin_pt: float = 36.0,
) -> Path:
    """Fallback mandiri Excel/CSV -> PDF berbasis openpyxl + reportlab."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.platypus import (
            PageBreak,
            Paragraph as RLParagraph,
            SimpleDocTemplate,
            Spacer,
            Table as RLTable,
            TableStyle,
        )
    except ImportError as exc:
        raise RuntimeError(
            "Fallback Excel -> PDF membutuhkan 'reportlab' (dan 'openpyxl' untuk .xlsx/.xlsm)."
        ) from exc

    sheets: list[tuple[str, list[list[str]]]] = []
    suffix = src.suffix.lower()

    if suffix == ".csv":
        with src.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            rows = [[str(cell or "") for cell in row] for row in reader]
        sheets.append((src.stem, rows))
    elif suffix in (".xlsx", ".xlsm"):
        try:
            from openpyxl import load_workbook  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "Konversi .xlsx/.xlsm tanpa LibreOffice membutuhkan 'openpyxl'."
            ) from exc
        wb = load_workbook(filename=str(src), data_only=True)
        try:
            for name in wb.sheetnames:
                ws = wb[name]
                rows: list[list[str]] = []
                for row in ws.iter_rows(values_only=True):
                    if any(v is not None and str(v).strip() != "" for v in row):
                        rows.append(["" if v is None else str(v) for v in row])
                sheets.append((name, rows))
        finally:
            wb.close()
    else:
        raise RuntimeError(
            f"Format {suffix} tidak didukung oleh fallback Python. Install LibreOffice untuk .xls."
        )

    # Gunakan orientasi landscape agar kolom tabel spreadsheet tidak terlalu sempit.
    pw, ph = max(page_size_pt), min(page_size_pt)
    margin = max(24.0, float(margin_pt))
    avail_w = max(120.0, pw - (margin * 2))

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SheetTitle",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        spaceAfter=6,
    )
    cell_style = ParagraphStyle(
        "SheetCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
    )

    def _esc(txt: str) -> str:
        return txt.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    story: list[object] = []
    for idx, (sheet_name, rows) in enumerate(sheets):
        story.append(RLParagraph(_esc(sheet_name), title_style))
        if rows:
            cols = max(1, max(len(r) for r in rows))
            normalized = [
                [RLParagraph(_esc(r[c] if c < len(r) else ""), cell_style) for c in range(cols)]
                for r in rows
            ]
            table = RLTable(normalized, colWidths=[avail_w / cols] * cols, repeatRows=1)
            table.setStyle(
                TableStyle([
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#9AA0A6")),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EAED")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ])
            )
            story.append(table)
        else:
            story.append(RLParagraph("(Sheet kosong)", cell_style))

        if idx < len(sheets) - 1:
            story.append(Spacer(1, 10))
            story.append(PageBreak())

    SimpleDocTemplate(
        str(dest),
        pagesize=(pw, ph),
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
    ).build(story)
    return dest


def excel_to_pdf(
    excel_path: str | Path,
    output_pdf: str | Path,
    page_size: str = "A4",
) -> Path:
    """Konversi file Excel (.xlsx/.xlsm/.xls/.csv) ke PDF: LibreOffice -> fallback Python."""
    src = Path(excel_path)
    if not src.exists():
        raise FileNotFoundError(f"File Excel tidak ditemukan: {src}")
    if src.suffix.lower() not in EXCEL_EXTS:
        raise ValueError("Hanya file .xlsx, .xlsm, .xls, atau .csv yang didukung.")

    dest = Path(output_pdf)
    if dest.suffix.lower() != ".pdf":
        dest = dest.with_suffix(".pdf")
    dest.parent.mkdir(parents=True, exist_ok=True)

    # 1. Prioritas utama: LibreOffice headless menjaga layout sheet & formula terbaik.
    soffice = find_libreoffice()
    if soffice:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            cmd = [
                soffice,
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(tmp_path),
                str(src),
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=False)
            converted = tmp_path / f"{src.stem}.pdf"
            if result.returncode == 0 and converted.exists():
                dest.write_bytes(converted.read_bytes())
                return dest

    # 2. Fallback mandiri Python untuk .xlsx/.xlsm/.csv.
    page_key = page_size.upper()
    size_pt = PAGE_SIZES_PT.get(page_key, PAGE_SIZES_PT["A4"])
    return _excel_fallback_python(src, dest, page_size_pt=size_pt)