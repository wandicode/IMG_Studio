# File: app/ui/doc_tab.py
from __future__ import annotations

from collections.abc import Callable
import customtkinter as ctk

from app.ui.doc_tab_parts import (
    MODES,
    MODE_DOCX_TO_PDF,
    MODE_EXCEL_TO_PDF,
    MODE_IMG_TO_PDF,
    MODE_PDF_TO_DOCX,
    MODE_PDF_TO_IMG,
    style_segmented,
)
from app.ui.doc_tab_parts.docx_to_pdf_card import DocxToPdfCard
from app.ui.doc_tab_parts.excel_to_pdf_card import ExcelToPdfCard
from app.ui.doc_tab_parts.img_to_pdf_card import ImgToPdfCard
from app.ui.doc_tab_parts.pdf_to_docx_card import PdfToDocxCard
from app.ui.doc_tab_parts.pdf_to_img_card import PdfToImgCard


class DocTab(ctk.CTkFrame):
    def __init__(
        self,
        master: ctk.CTkBaseClass,
        quality_provider: Callable[[], int] | None = None,
    ) -> None:
        super().__init__(master, fg_color="transparent")
        # Fallback lambda memastikan DocTab tetap aman walau dipanggil tanpa provider dari window utama.
        self._quality_provider = quality_provider or (lambda: 88)
        self._current_mode = MODE_IMG_TO_PDF
        self._build_layout()
        # Sinkronkan tampilan awal agar hanya card mode aktif yang terpasang.
        self._on_mode_change(self._current_mode)

    def _build_layout(self) -> None:
        # Baris 1 diberi weight=1 agar area kerja scrollable memenuhi sisa tinggi tab.
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Panel pemilih mode di atas memaksa user memilih jenis konversi dulu sebelum input file.
        selector_card = ctk.CTkFrame(self, corner_radius=12)
        selector_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        selector_card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            selector_card,
            text="Pilih Jenis Konversi",
            font=ctk.CTkFont(size=15, weight="bold"),
        ).grid(row=0, column=0, padx=(16, 12), pady=14, sticky="w")

        self.mode_selector = ctk.CTkSegmentedButton(
            selector_card,
            values=MODES,
            command=self._on_mode_change,
        )
        style_segmented(self.mode_selector)
        self.mode_selector.set(self._current_mode)
        self.mode_selector.grid(row=0, column=1, padx=(0, 16), pady=14, sticky="ew")

        # CTkScrollableFrame mencegah tombol bawah terpotong pada layar pendek atau daftar file panjang.
        self.workspace_container = ctk.CTkScrollableFrame(self, fg_color="transparent", corner_radius=0)
        self.workspace_container.grid(row=1, column=0, sticky="nsew")
        self.workspace_container.grid_columnconfigure(0, weight=1)
        self.workspace_container.grid_rowconfigure(0, weight=1)

        # Instansiasi semua card sekali di awal agar state tiap mode (file & tombol Buka Folder) bertahan.
        self.cards: dict[str, ctk.CTkFrame] = {
            MODE_IMG_TO_PDF: ImgToPdfCard(self.workspace_container, self._quality_provider),
            MODE_DOCX_TO_PDF: DocxToPdfCard(self.workspace_container),
            MODE_EXCEL_TO_PDF: ExcelToPdfCard(self.workspace_container),
            MODE_PDF_TO_DOCX: PdfToDocxCard(self.workspace_container, self._quality_provider),
            MODE_PDF_TO_IMG: PdfToImgCard(self.workspace_container, self._quality_provider),
        }

    def _on_mode_change(self, mode: str) -> None:
        self._current_mode = mode
        # Gunakan grid_remove() (bukan destroy) agar state input dan _last_dir tidak hilang saat pindah mode.
        for key, card in self.cards.items():
            if key == mode:
                card.grid(row=0, column=0, sticky="nsew")
            else:
                card.grid_remove()