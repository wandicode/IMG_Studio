# File: app/ui/doc_tab_parts/pdf_to_docx_card.py
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk

from app.services.doc_ops import pdf_to_docx
from .common import open_folder, style_folder_button, style_primary_button


class PdfToDocxCard(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass, quality_provider: Callable[[], int]) -> None:
        super().__init__(master, corner_radius=12)
        # Dipakai untuk kompresi gambar fallback jika ada halaman PDF berupa scan.
        self._quality_provider = quality_provider
        self._source: Path | None = None
        self._last_dir: Path | None = None
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text="PDF → Word (.docx)",
            font=ctk.CTkFont(size=17, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, padx=18, pady=(18, 2), sticky="w")

        ctk.CTkLabel(
            self,
            text="Ekstrak teks per halaman; halaman scan otomatis dikonversi ke ukuran wajar.",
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
        self.file_label.grid(row=3, column=0, columnspan=2, padx=18, pady=(0, 10), sticky="w")

        self.status_label = ctk.CTkLabel(self, text="Siap dikonversi.", text_color="gray70")
        self.status_label.grid(row=4, column=0, columnspan=2, padx=18, pady=(0, 18), sticky="w")

        convert_btn = ctk.CTkButton(self, text="Konversi ke DOCX...", height=40, command=self._on_convert)
        style_primary_button(convert_btn)
        convert_btn.grid(row=5, column=0, sticky="ew", padx=(18, 8), pady=(0, 18))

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
            title="Pilih File PDF", filetypes=[("PDF Document", "*.pdf")]
        )
        if not file_path:
            return
        self._source = Path(file_path)
        self.file_label.configure(text=self._source.name)
        self.status_label.configure(text="Siap dikonversi.")

    def _on_convert(self) -> None:
        if self._source is None:
            messagebox.showwarning("Belum Ada File", "Pilih file PDF terlebih dahulu.")
            return
        out_path = filedialog.asksaveasfilename(
            title="Simpan File Word (.docx)",
            initialfile=f"{self._source.stem}.docx",
            defaultextension=".docx",
            filetypes=[("Word Document", "*.docx")],
        )
        if not out_path:
            return
        try:
            # DPI scan dikunci ke 150 agar hasil tetap terbaca tanpa membebani memori/ukuran file.
            saved = pdf_to_docx(
                self._source,
                out_path,
                render_scan_dpi=150,
                jpeg_quality=self._quality_provider(),
            )
            self._last_dir = saved.parent
            self.open_btn.configure(state="normal")
            self.status_label.configure(text=f"Selesai: {saved.name}")
            messagebox.showinfo("Berhasil", f"DOCX tersimpan di:\n{saved}")
        except Exception as exc:
            self.status_label.configure(text="Gagal mengonversi PDF ke DOCX.")
            messagebox.showerror("Gagal Konversi PDF", str(exc))