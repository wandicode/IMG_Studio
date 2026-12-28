from __future__ import annotations
"""Wadah kanvas halaman dan strip thumbnail Edit PDF."""

from collections.abc import Callable

import customtkinter as ctk
from app.ui.theme_orange import CARD_BG, HAIRLINE_BORDER

from app.edit_pdf.canvas_widget import PdfCanvasView
from app.edit_pdf.controller import PdfEditorController
from app.edit_pdf.thumbnail_bar import ThumbnailStripView


class CenterCanvasPanel(ctk.CTkFrame):
    """Wadah canvas halaman, thumbnail, dan resize responsif."""

    def __init__(
        self,
        master,
        controller: PdfEditorController,
        *,
        on_page_selected: Callable[[int], None],
        on_selection_changed: Callable[[], None],
        on_items_changed: Callable[[], None],
    ) -> None:
        super().__init__(
            master,
            corner_radius=12,
            fg_color=CARD_BG,
            border_width=1,
            border_color=HAIRLINE_BORDER,
        )
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.thumbnail_strip = ThumbnailStripView(
            self,
            on_page_selected=on_page_selected,
        )
        self.thumbnail_strip.grid(row=0, column=0, sticky="ew", padx=10, pady=(8, 4))

        self.canvas_view = PdfCanvasView(
            self,
            controller,
            on_selection_changed=on_selection_changed,
            on_items_changed=on_items_changed,
        )
        self.canvas_view.grid(row=1, column=0, sticky="nsew", padx=10, pady=(4, 10))

        self.bind("<Configure>", self._on_resize)

    def _on_resize(self, event) -> None:
        """Sinkronkan ulang overlay setelah ukuran panel berubah."""
        if event.width < 100:
            return
        self.canvas_view.redraw_signatures()
