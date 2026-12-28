# File: app/ui/doc_tab_parts/pdf_to_img_card.py
from __future__ import annotations
"""Card UI untuk merender halaman PDF menjadi gambar."""

from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog
import customtkinter as ctk

from app.services.doc_ops import pdf_to_images
from app.ui.notifications import show_error, show_info, show_warning
from .common import open_folder, style_folder_button, style_option_menu, style_primary_button


class PdfToImgCard(ctk.CTkFrame):
    """Card konversi PDF ke beberapa gambar pada folder tujuan."""
    def __init__(self, master: ctk.CTkBaseClass, quality_provider: Callable[[], int]) -> None:
        super().__init__(master, corner_radius=12)
        self._quality_provider = quality_provider
        self._source: Path | None = None
        # Menyimpan folder hasil render terakhir (bukan file tunggal karena 1 PDF = banyak gambar).
        self._last_dir: Path | None = None
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text="PDF → Gambar (JPG / WEBP)",
            font=ctk.CTkFont(size=17, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, padx=18, pady=(18, 2), sticky="w")

        ctk.CTkLabel(
            self,
            text="Konversi setiap halaman PDF menjadi file JPG atau WEBP dengan resolusi otomatis.",
            text_color="gray75",
        ).grid(row=1, column=0, columnspan=2, padx=18, pady=(0, 14), sticky="w")

        pick_btn = ctk.CTkButton(self, text="Pilih File PDF...", command=self._on_pick)
        style_primary_button(pick_btn)
        pick_btn.grid(row=2, column=0, columnspan=2, sticky="ew", padx=18, pady=(0, 10))

        self.file_label = ctk.CTkLabel(
            self,
            text="Belum ada file PDF dipilih",
            wraplength=700,
            justify="left",
            text_color="gray75",
        )
        self.file_label.grid(row=3, column=0, columnspan=2, padx=18, pady=(0, 12), sticky="w")

        ctk.CTkLabel(self, text="Format Output").grid(row=4, column=0, columnspan=2, padx=18, sticky="w")
        # Format output dibatasi ke JPG atau WEBP sesuai standar ekspor aplikasi.
        self.fmt_menu = ctk.CTkOptionMenu(self, values=["JPG", "WEBP"])
        style_option_menu(self.fmt_menu)
        self.fmt_menu.set("JPG")
        self.fmt_menu.grid(row=5, column=0, columnspan=2, sticky="ew", padx=18, pady=(4, 14))

        self.status_label = ctk.CTkLabel(
            self,
            text="Siap dikonversi.",
            text_color="gray70",
            wraplength=700,
            justify="left",
        )
        self.status_label.grid(row=6, column=0, columnspan=2, padx=18, pady=(0, 14), sticky="w")

        convert_btn = ctk.CTkButton(self, text="Konversi ke Gambar...", height=40, command=self._on_convert)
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
            title="Pilih File PDF", filetypes=[("PDF Document", "*.pdf")]
        )
        if not file_path:
            return
        self._source = Path(file_path)
        self.file_label.configure(text=self._source.name)
        self.status_label.configure(text="Siap dikonversi.")

    def _on_convert(self) -> None:
        if self._source is None:
            show_warning("Belum Ada File", "Pilih file PDF terlebih dahulu.", self)
            return
        fmt = self.fmt_menu.get()
        out_dir = filedialog.askdirectory(title=f"Pilih Folder Hasil {fmt}")
        if not out_dir:
            return
        try:
            # DPI 150 dipilih sebagai nilai wajar otomatis agar tajam namun tetap cepat.
            files = pdf_to_images(
                self._source,
                out_dir,
                fmt=fmt,
                dpi=150,
                quality=self._quality_provider(),
            )
            self._last_dir = Path(out_dir)
            self.open_btn.configure(state="normal")
            self.status_label.configure(text=f"{len(files)} halaman ({fmt}) tersimpan.")
            show_info("Berhasil", f"{len(files)} halaman tersimpan di:\n{out_dir}", self)
        except Exception as exc:
            self.status_label.configure(text="Gagal mengonversi PDF ke gambar.")
            show_error("Gagal Konversi PDF", "PDF belum dapat diubah menjadi gambar. Coba file lain.", self)