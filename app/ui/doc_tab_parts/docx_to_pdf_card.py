# File: app/ui/doc_tab_parts/docx_to_pdf_card.py
from __future__ import annotations
"""Card UI untuk konversi DOCX ke PDF."""

import threading
from pathlib import Path
from tkinter import filedialog
import customtkinter as ctk
from app.ui.theme_orange import CARD_BG, HAIRLINE_BORDER

from app.services.doc_ops import docx_to_pdf_with_result
from app.ui.notifications import show_error, show_info, show_warning
from .common import open_folder, style_folder_button, style_primary_button


class DocxToPdfCard(ctk.CTkFrame):
    """Card konversi dengan pemilihan file, status, dan folder output."""
    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master, corner_radius=12)
        # Path file .docx sumber yang dipilih user.
        self._source: Path | None = None
        # Direktori output PDF terakhir untuk tombol "Buka Folder".
        self._last_dir: Path | None = None
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text="Word (.docx) → PDF",
            font=ctk.CTkFont(size=17, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, padx=18, pady=(18, 2), sticky="w")

        # Informasikan urutan engine konversi agar user paham jika hasil fallback sedikit berbeda.
        ctk.CTkLabel(
            self,
            text="Siap mengonversi DOCX menjadi PDF.",
            text_color="gray75",
        ).grid(row=1, column=0, padx=18, pady=(0, 14), sticky="w")

        self.engine_badge = ctk.CTkLabel(
            self,
            text="Status: Siap",
            text_color="#FDBA74",
            fg_color="#332A23",
            corner_radius=8,
            padx=10,
            pady=4,
        )
        self.engine_badge.grid(row=1, column=1, padx=(0, 18), pady=(0, 14), sticky="e")

        pick_btn = ctk.CTkButton(self, text="Pilih File .docx...", command=self._on_pick)
        style_primary_button(pick_btn)
        pick_btn.grid(row=2, column=0, columnspan=2, sticky="ew", padx=18, pady=(0, 10))

        # wraplength menjaga nama file panjang tetap rapi tanpa mendorong lebar card.
        self.file_label = ctk.CTkLabel(
            self,
            text="Belum ada file .docx dipilih",
            wraplength=700,
            justify="left",
            text_color="gray75",
        )
        self.file_label.grid(row=3, column=0, columnspan=2, padx=18, pady=(0, 8), sticky="w")

        self.status_label = ctk.CTkLabel(
            self,
            text="Siap dikonversi.",
            text_color="gray70",
            wraplength=700,
            justify="left",
        )
        self.status_label.grid(row=4, column=0, columnspan=2, padx=18, pady=(0, 18), sticky="w")

        self.convert_btn = ctk.CTkButton(
            self,
            text="Konversi ke PDF...",
            height=40,
            command=self._on_convert,
        )
        style_primary_button(self.convert_btn)
        self.convert_btn.grid(row=5, column=0, sticky="ew", padx=(18, 8), pady=(0, 18))

        self.open_btn = ctk.CTkButton(
            self,
            text="Buka Folder",
            width=120,
            state="disabled",
            command=lambda: open_folder(self._last_dir),
        )
        style_folder_button(self.open_btn)
        self.open_btn.grid(row=5, column=1, sticky="e", padx=(0, 18), pady=(0, 18))

    def _on_pick(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Pilih File Word", filetypes=[("Word Document", "*.docx")]
        )
        if not file_path:
            return
        self._source = Path(file_path)
        self.file_label.configure(text=self._source.name)
        self.status_label.configure(text="Siap dikonversi.")

    def _on_convert(self) -> None:
        if self._source is None:
            show_warning("Belum Ada File", "Pilih file .docx terlebih dahulu.", self)
            return
        out_dir = filedialog.askdirectory(title="Pilih Folder Output PDF")
        if not out_dir:
            return
        self.convert_btn.configure(state="disabled", text="Sedang dikonversi...")
        self.status_label.configure(
            text="Sedang memproses dokumen..."
        )

        def _worker() -> None:
            try:
                result = docx_to_pdf_with_result(self._source, out_dir)
                self.after(0, lambda: self._finish_conversion(result))
            except Exception as exc:
                self.after(0, lambda: self._finish_conversion_error(exc))

        threading.Thread(target=_worker, daemon=True).start()

    def _finish_conversion(self, result) -> None:
        if not self.winfo_exists():
            return
        self.convert_btn.configure(state="normal", text="Konversi ke PDF...")
        try:
            saved = result.output_path
            self.engine_badge.configure(text="Status: Berhasil")
            self._last_dir = saved.parent
            self.open_btn.configure(state="normal")
            status = f"Berhasil: {saved.name}"
            if result.engine == "fallback Python":
                status += (
                    "\nPeringatan: layout kompleks, foto/header dapat bergeser. "
                    "Periksa hasil sebelum dibagikan."
                )
            self.status_label.configure(text=status)
            if result.engine == "fallback Python":
                show_warning(
                    "Berhasil",
                    "PDF sudah tersimpan. Periksa tata letaknya sebelum dibagikan.",
                    self,
                )
            else:
                show_info(
                    "Berhasil",
                    f"PDF tersimpan di:\n{saved}",
                    self,
                )
        except Exception as exc:
            self._finish_conversion_error(exc)

    def _finish_conversion_error(self, exc: Exception) -> None:
        if not self.winfo_exists():
            return
        self.convert_btn.configure(state="normal", text="Konversi ke PDF...")
        self.status_label.configure(text="Gagal mengonversi DOCX.")
        show_error("Gagal Konversi DOCX", "Dokumen belum dapat dikonversi. Coba file lain atau periksa file sumber.", self)