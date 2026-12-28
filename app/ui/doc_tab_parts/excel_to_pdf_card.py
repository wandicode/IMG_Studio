# File: app/ui/doc_tab_parts/excel_to_pdf_card.py
from __future__ import annotations
"""Card UI untuk konversi Excel atau CSV ke PDF."""

from pathlib import Path
from tkinter import filedialog
import customtkinter as ctk

from app.services.doc_ops import excel_to_pdf
from app.ui.notifications import show_error, show_info, show_warning
from .common import open_folder, style_folder_button, style_option_menu, style_primary_button


class ExcelToPdfCard(ctk.CTkFrame):
    """Card konversi spreadsheet/CSV dengan ukuran kertas opsional."""
    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master, corner_radius=12)
        # Path file spreadsheet (.xlsx/.xlsm/.xls/.csv) sumber.
        self._source: Path | None = None
        # Direktori hasil PDF terakhir untuk tombol "Buka Folder".
        self._last_dir: Path | None = None
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text="Excel (.xlsx / .xlsm / .xls / .csv) → PDF",
            font=ctk.CTkFont(size=17, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, padx=18, pady=(18, 2), sticky="w")

        # LibreOffice dipakai utama jika tersedia; fallback Python memakai openpyxl + reportlab.
        ctk.CTkLabel(
            self,
            text="Siap mengonversi Excel menjadi PDF.",
            text_color="gray75",
        ).grid(row=1, column=0, columnspan=2, padx=18, pady=(0, 14), sticky="w")

        pick_btn = ctk.CTkButton(self, text="Pilih File Excel...", command=self._on_pick)
        style_primary_button(pick_btn)
        pick_btn.grid(row=2, column=0, columnspan=2, sticky="ew", padx=18, pady=(0, 10))

        self.file_label = ctk.CTkLabel(
            self,
            text="Belum ada file Excel dipilih",
            wraplength=700,
            justify="left",
            text_color="gray75",
        )
        self.file_label.grid(row=3, column=0, columnspan=2, padx=18, pady=(0, 10), sticky="w")

        ctk.CTkLabel(self, text="Ukuran Kertas").grid(
            row=4, column=0, columnspan=2, padx=18, sticky="w"
        )
        # Ukuran kertas dipakai saat jalur fallback Python merender tabel ke PDF.
        self.page_size_menu = ctk.CTkOptionMenu(self, values=["A4", "LETTER", "F4"])
        style_option_menu(self.page_size_menu)
        self.page_size_menu.set("A4")
        self.page_size_menu.grid(row=5, column=0, columnspan=2, sticky="ew", padx=18, pady=(4, 14))

        self.status_label = ctk.CTkLabel(
            self,
            text="Siap dikonversi.",
            text_color="gray70",
            wraplength=700,
            justify="left",
        )
        self.status_label.grid(row=6, column=0, columnspan=2, padx=18, pady=(0, 16), sticky="w")

        convert_btn = ctk.CTkButton(self, text="Konversi ke PDF...", height=40, command=self._on_convert)
        style_primary_button(convert_btn)
        convert_btn.grid(row=7, column=0, sticky="ew", padx=(18, 8), pady=(0, 18))

        self.open_btn = ctk.CTkButton(
            self,
            text="Buka Folder",
            width=120,
            state="disabled",
            command=lambda: open_folder(self._last_dir),
        )
        style_folder_button(self.open_btn)
        self.open_btn.grid(row=7, column=1, sticky="e", padx=(0, 18), pady=(0, 18))

    def _on_pick(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Pilih File Excel",
            filetypes=[("Excel / CSV", "*.xlsx *.xlsm *.xls *.csv"), ("Semua file", "*.*")],
        )
        if not file_path:
            return
        self._source = Path(file_path)
        self.file_label.configure(text=self._source.name)
        self.status_label.configure(text="Siap dikonversi.")

    def _on_convert(self) -> None:
        if self._source is None:
            show_warning("Belum Ada File", "Pilih file Excel terlebih dahulu.", self)
            return
        out_path = filedialog.asksaveasfilename(
            title="Simpan PDF dari Excel",
            initialfile=f"{self._source.stem}.pdf",
            defaultextension=".pdf",
            filetypes=[("PDF Document", "*.pdf")],
        )
        if not out_path:
            return
        try:
            saved = excel_to_pdf(self._source, out_path, page_size=self.page_size_menu.get())
            self._last_dir = saved.parent
            self.open_btn.configure(state="normal")
            self.status_label.configure(text=f"Selesai: {saved.name}")
            show_info("Berhasil", f"PDF tersimpan di:\n{saved}", self)
        except Exception as exc:
            self.status_label.configure(text="Gagal mengonversi Excel ke PDF.")
            show_error("Gagal Konversi Excel", "File belum dapat dikonversi. Coba file Excel atau lokasi lain.", self)