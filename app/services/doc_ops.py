# File: app/services/doc_ops.py
from __future__ import annotations

# Facade re-export agar pemanggil lama (seperti doc_tab_parts/*.py) tidak perlu ubah import.
from app.services.doc_ops_parts import (
    EXCEL_EXTS,
    PAGE_SIZES_PT,
    docx_to_pdf,
    excel_to_pdf,
    find_libreoffice,
    images_to_pdf,
    pdf_to_docx,
    pdf_to_images,
)

__all__ = [
    "PAGE_SIZES_PT",
    "EXCEL_EXTS",
    "find_libreoffice",
    "images_to_pdf",
    "docx_to_pdf",
    "excel_to_pdf",
    "pdf_to_docx",
    "pdf_to_images",
]