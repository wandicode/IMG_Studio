# File: app/services/docx_fallback.py
from __future__ import annotations
"""Fallback Python untuk menulis DOCX ke PDF tanpa aplikasi Office."""

import tempfile
from pathlib import Path
from PIL import Image
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT


def _escape(text: str) -> str:
    """Escape karakter XML agar teks pengguna aman di markup ReportLab."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _runs_to_markup(para) -> str:
    """Gabungkan format teks run menjadi markup paragraf fallback."""
    parts: list[str] = []
    for run in para.runs:
        txt = _escape(run.text or "")
        if not txt:
            continue
        txt = txt.replace("\n", "<br/>")
        if run.bold:
            txt = f"<b>{txt}</b>"
        if run.italic:
            txt = f"<i>{txt}</i>"
        if run.underline:
            txt = f"<u>{txt}</u>"
        parts.append(txt)
    if parts:
        return "".join(parts)
    return _escape(para.text or "").replace("\n", "<br/>")


def _has_page_break(para, qn) -> bool:
    """Deteksi break halaman eksplisit agar urutan body tetap dipertahankan."""
    for br in para._p.findall(qn("w:br")):
        if br.get(qn("w:type")) == "page":
            return True
    return False


def _is_list_para(para) -> bool:
    """Kenali paragraph bernomor agar fallback dapat memakai bullet."""
    p_pr = para._p.pPr
    return p_pr is not None and p_pr.numPr is not None


def _alignment(para) -> int:
    """Petakan alignment python-docx ke konstanta ReportLab."""
    align = str(para.alignment or "").upper()
    if "CENTER" in align:
        return TA_CENTER
    if "RIGHT" in align:
        return TA_RIGHT
    if "JUSTIFY" in align:
        return TA_JUSTIFY
    return TA_LEFT


def docx_to_pdf_fallback_python(
    docx_path: Path,
    output_pdf: Path,
    page_size_pt: tuple[float, float],
    margin_pt: float = 51.0,
) -> Path:
    """Fallback mandiri berbasis python-docx + reportlab."""
    try:
        from docx import Document
        from docx.oxml.ns import qn
        from docx.oxml.table import CT_Tbl
        from docx.oxml.text.paragraph import CT_P
        from docx.table import Table
        from docx.text.paragraph import Paragraph
    except ImportError as exc:
        raise RuntimeError(
            "Fallback DOCX -> PDF membutuhkan 'python-docx' dan 'reportlab'."
        ) from exc

    try:
        from reportlab.lib import colors
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.platypus import (
            Image as RLImage,
            PageBreak,
            Paragraph as RLParagraph,
            SimpleDocTemplate,
            Spacer,
            Table as RLTable,
            TableStyle,
        )
    except ImportError as exc:
        raise RuntimeError(
            "Fallback DOCX -> PDF membutuhkan 'python-docx' dan 'reportlab'."
        ) from exc

    page_w, page_h = page_size_pt
    margin = max(24.0, float(margin_pt))
    avail_w = max(72.0, page_w - (margin * 2))

    doc = Document(str(docx_path))
    styles = getSampleStyleSheet()
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10.5,
        leading=15,
        spaceAfter=5,
    )
    head_style = ParagraphStyle(
        "Head",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=18,
        spaceBefore=9,
        spaceAfter=4,
    )
    cell_style = ParagraphStyle(
        "Cell",
        parent=body_style,
        fontSize=9.5,
        leading=13,
        spaceAfter=0,
    )

    story: list[object] = []
    temp_imgs: list[Path] = []
    used_rids: set[str] = set()

    def _add_inline_images(para: Paragraph) -> None:
        for blip in para._p.xpath(".//a:blip"):
            rid = blip.get(qn("r:embed"))
            if not rid or rid in used_rids:
                continue
            rel = doc.part.rels.get(rid)
            if rel is None or "image" not in rel.reltype:
                continue
            used_rids.add(rid)
            suffix = Path(str(rel.target_ref)).suffix or ".png"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(rel.target_part.blob)
                tmp_path = Path(tmp.name)
            temp_imgs.append(tmp_path)
            try:
                with Image.open(tmp_path) as img:
                    iw, ih = img.size
            except Exception as exc:
                raise RuntimeError(f"Gagal membaca gambar inline DOCX: {exc}") from exc
            if iw > 0 and ih > 0:
                avail_h = max(72.0, page_h - (margin * 2))
                scale = min(1.0, avail_w / float(iw), avail_h / float(ih))
                story.append(RLImage(str(tmp_path), width=max(1.0, iw * scale), height=max(1.0, ih * scale)))
                story.append(Spacer(1, 6))

    try:
        header_texts: list[str] = []
        for section in doc.sections:
            for para in section.header.paragraphs:
                text = _runs_to_markup(para).strip()
                if text and text not in header_texts:
                    header_texts.append(text)
        for text in header_texts:
            story.append(
                RLParagraph(
                    text,
                    ParagraphStyle(
                        "Header",
                        parent=body_style,
                        fontSize=8.5,
                        leading=11,
                        alignment=TA_CENTER,
                        textColor=colors.HexColor("#5F6368"),
                        spaceAfter=8,
                    ),
                )
            )

        for child in doc.element.body.iterchildren():
            if isinstance(child, CT_P):
                para = Paragraph(child, doc)
                _add_inline_images(para)
                markup = _runs_to_markup(para).strip()
                style_name = (para.style.name or "").lower() if para.style else ""
                align = _alignment(para)

                if para.text.strip():
                    if "heading 1" in style_name or "title" in style_name:
                        st = ParagraphStyle(
                            "H1",
                            parent=head_style,
                            fontSize=15,
                            leading=21,
                            alignment=align,
                        )
                        story.append(RLParagraph(markup, st))
                    elif "heading" in style_name:
                        story.append(
                            RLParagraph(
                                markup,
                                ParagraphStyle("H2", parent=head_style, alignment=align),
                            )
                        )
                    elif _is_list_para(para):
                        st = ParagraphStyle(
                            "List",
                            parent=body_style,
                            leftIndent=16,
                            firstLineIndent=-10,
                            alignment=align,
                        )
                        story.append(RLParagraph(f"• {markup}", st))
                    else:
                        story.append(
                            RLParagraph(
                                markup,
                                ParagraphStyle("P", parent=body_style, alignment=align),
                            )
                        )
                elif not para._p.xpath(".//a:blip"):
                    story.append(Spacer(1, 5))

                if _has_page_break(para, qn):
                    story.append(PageBreak())

            elif isinstance(child, CT_Tbl):
                table = Table(child, doc)
                rows = [
                    [
                        RLParagraph(
                            "<br/>".join(
                                filter(None, (_runs_to_markup(p).strip() for p in c.paragraphs))
                            ),
                            cell_style,
                        )
                        for c in r.cells
                    ]
                    for r in table.rows
                ]
                cols = max((len(r) for r in rows), default=1)
                for r in rows:
                    while len(r) < cols:
                        r.append(RLParagraph("", cell_style))
                if rows:
                    rl_table = RLTable(rows, colWidths=[avail_w / cols] * cols, repeatRows=1)
                    rl_table.setStyle(
                        TableStyle([
                            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#9AA0A6")),
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAECEF")),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                            ("LEFTPADDING", (0, 0), (-1, -1), 6),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                        ])
                    )
                    story.append(rl_table)
                    story.append(Spacer(1, 8))

        try:
            SimpleDocTemplate(
                str(output_pdf),
                pagesize=(page_w, page_h),
                leftMargin=margin,
                rightMargin=margin,
                topMargin=margin,
                bottomMargin=margin,
            ).build(story or [RLParagraph("(Dokumen kosong)", body_style)])
        except Exception as exc:
            raise RuntimeError(f"Gagal membuat PDF fallback Python: {exc}") from exc
    finally:
        for tmp_path in temp_imgs:
            tmp_path.unlink(missing_ok=True)

    return output_pdf