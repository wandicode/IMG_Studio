from __future__ import annotations
"""Jendela utama, tab shell, ikon, dan integrasi fitur IMG_Studio."""

from pathlib import Path
import sys
import customtkinter as ctk

from app.compress import CompressTab
from app.ui.doc_tab import DocTab
from app.ui.image_tab import ImageTab
from app.edit_pdf import EditPdfTabView
from app.ui.theme_orange import (
    ACCENT_ORANGE,
    ACCENT_ORANGE_HOVER,
    ACCENT_ORANGE_SURFACE_HOVER,
    ACCENT_ORANGE_TEXT,
    WINDOW_BG,
    SHELL_BG,
    HAIRLINE_BORDER,
    style_widget_tree,
)


def _resource_path(rel_path: str) -> str:
    """Cari lokasi aset untuk mode source maupun hasil build PyInstaller."""
    frozen_base = getattr(sys, "_MEIPASS", None)
    if frozen_base:
        candidate = Path(frozen_base) / rel_path
        if candidate.exists():
            return str(candidate)

    exe_dir = Path(sys.executable).resolve().parent
    for candidate in (
        exe_dir / rel_path,
        exe_dir / "_internal" / rel_path,
        Path(__file__).resolve().parents[2] / rel_path,
    ):
        if candidate.exists():
            return str(candidate)

    return str(Path(__file__).resolve().parents[2] / rel_path)


class ImgStudioWindow(ctk.CTk):
    """Jendela utama IMG_Studio dengan tab TTD & Gambar, Dokumen, dan Kompres."""

    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_widget_scaling(1.0)
        ctk.set_window_scaling(1.0)
        # Tetap set default theme agar widget internal CTk yang tidak di-override punya fallback aman.
        ctk.set_default_color_theme("blue")
        self.configure(fg_color=WINDOW_BG)

        self.title("IMG_Studio")
        self.geometry("1180x720")
        self.minsize(1120, 680)

        self._apply_window_icon()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        tabs = ctk.CTkTabview(
            self,
            fg_color=SHELL_BG,
            border_width=1,
            border_color=HAIRLINE_BORDER,
            corner_radius=12,
        )
        tabs.grid(row=0, column=0, sticky="nsew", padx=12, pady=12)
        # CTkTabview menyimpan bar tab di atribut internal _segmented_button.
        self._apply_tabview_orange(tabs)

        image_tab = ImageTab(tabs.add("TTD & Gambar"))
        image_tab.pack(fill="both", expand=True)

        doc_tab = DocTab(
            tabs.add("Dokumen"),
            quality_provider=image_tab.get_jpeg_quality,
        )
        doc_tab.pack(fill="both", expand=True)

        compress_tab = CompressTab(tabs.add("Kompres"))
        compress_tab.pack(fill="both", expand=True)

        pdf_editor = EditPdfTabView(tabs.add("Edit PDF"))
        pdf_editor.pack(fill="both", expand=True)

        # Terapkan tema burnt orange ke tab Kompres setelah seluruh kontrolnya selesai dibuat.
        self.after_idle(lambda: style_widget_tree(compress_tab))

    def _apply_window_icon(self) -> None:
        ico_path = Path(_resource_path("snake.ico"))
        if not ico_path.exists():
            return

        def _set_icon() -> None:
            try:
                self.iconbitmap(str(ico_path))
            except Exception:
                pass
            try:
                self.wm_iconbitmap(str(ico_path))
            except Exception:
                pass

        _set_icon()
        self.after(200, _set_icon)

    @staticmethod
    def _apply_tabview_orange(tabs: ctk.CTkTabview) -> None:
        seg = getattr(tabs, "_segmented_button", None)
        if seg is not None:
            seg.configure(
                selected_color=ACCENT_ORANGE,
                selected_hover_color=ACCENT_ORANGE_HOVER,
                unselected_hover_color=ACCENT_ORANGE_SURFACE_HOVER,
                text_color=ACCENT_ORANGE_TEXT,
                fg_color=SHELL_BG,
                height=44,
                corner_radius=8,
            )