# File: app/ui/doc_tab_parts/common.py
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

# Re-export konstanta dan helper tema agar seluruh modul memakai satu sumber warna.
from app.ui.theme_orange import (
    ACCENT_ORANGE,
    ACCENT_ORANGE_BORDER,
    ACCENT_ORANGE_HOVER,
    ACCENT_ORANGE_PRESSED,
    ACCENT_ORANGE_SURFACE,
    ACCENT_ORANGE_SURFACE_HOVER,
    ACCENT_ORANGE_TEXT,
    ACCENT_ORANGE_TEXT_DISABLED,
    ACCENT_ORANGE_TEXT_MUTED,
    style_checkbox,
    style_folder_button,
    style_option_menu,
    style_primary_button,
    style_secondary_button,
    style_segmented,
    style_slider,
    style_switch,
    style_widget_tree,
)

# Label mode dipakai seragam sebagai nilai CTkSegmentedButton dan kunci mapping card di DocTab.
MODE_IMG_TO_PDF = "Gambar → PDF"
MODE_DOCX_TO_PDF = "DOCX → PDF"
MODE_EXCEL_TO_PDF = "Excel → PDF"
MODE_PDF_TO_DOCX = "PDF → DOCX"
MODE_PDF_TO_IMG = "PDF → Gambar"

# Urutan list menentukan urutan tombol segmented dari kiri ke kanan di UI.
MODES = [
    MODE_IMG_TO_PDF,
    MODE_DOCX_TO_PDF,
    MODE_EXCEL_TO_PDF,
    MODE_PDF_TO_DOCX,
    MODE_PDF_TO_IMG,
]

__all__ = [
    "MODES",
    "MODE_IMG_TO_PDF",
    "MODE_DOCX_TO_PDF",
    "MODE_EXCEL_TO_PDF",
    "MODE_PDF_TO_DOCX",
    "MODE_PDF_TO_IMG",
    "ACCENT_ORANGE",
    "ACCENT_ORANGE_HOVER",
    "ACCENT_ORANGE_PRESSED",
    "ACCENT_ORANGE_BORDER",
    "ACCENT_ORANGE_TEXT",
    "ACCENT_ORANGE_TEXT_MUTED",
    "ACCENT_ORANGE_TEXT_DISABLED",
    "ACCENT_ORANGE_SURFACE",
    "ACCENT_ORANGE_SURFACE_HOVER",
    "open_folder",
    "style_primary_button",
    "style_secondary_button",
    "style_folder_button",
    "style_segmented",
    "style_option_menu",
    "style_checkbox",
    "style_slider",
    "style_switch",
    "style_widget_tree",
]


def open_folder(folder: Path | None) -> None:
    """Buka folder output di file manager OS (Windows/macOS/Linux) jika direktori valid."""
    # Guard awal: cegah error saat tombol dipicu sebelum ada hasil atau folder sudah dihapus.
    if folder is None or not folder.exists():
        return

    if sys.platform.startswith("win"):
        # os.startfile khusus Windows; subprocess dipakai di OS lain agar lintas-platform.
        os.startfile(str(folder))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.run(["open", str(folder)], check=False)
    else:
        subprocess.run(["xdg-open", str(folder)], check=False)