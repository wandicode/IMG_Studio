# File: app/ui/doc_tab_parts/docx_to_pdf_card.py
from __future__ import annotations

from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk

from app.services.doc_ops import docx_to_pdf
from .common import open_folder, style_folder_button, style_primary_button


class DocxToPdfCard(ctk.CTkFrame):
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
            text="Prioritas: LibreOffice → Word → fallback Python.",
            text_color="gray75",
        ).grid(row=1, column=0, columnspan=2, padx=18, pady=(0, 14), sticky="w")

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

        self.status_label = ctk.CTkLabel(self, text="Siap dikonversi.", text_color="gray70")
        self.status_label.grid(row=4, column=0, columnspan=2, padx=18, pady=(0, 18), sticky="w")

        convert_btn = ctk.CTkButton(self, text="Konversi ke PDF...", height=40, command=self._on_convert)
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
            title="Pilih File Word", filetypes=[("Word Document", "*.docx")]
        )
        if not file_path:
            return
        self._source = Path(file_path)
        self.file_label.configure(text=self._source.name)
        self.status_label.configure(text="Siap dikonversi.")

    def _on_convert(self) -> None:
        if self._source is None:
            messagebox.showwarning("Belum Ada File", "Pilih file .docx terlebih dahulu.")
            return
        out_dir = filedialog.askdirectory(title="Pilih Folder Output PDF")
        if not out_dir:
            return
        try:
            saved = docx_to_pdf(self._source, out_dir)
            self._last_dir = saved.parent
            self.open_btn.configure(state="normal")
            self.status_label.configure(text=f"Selesai: {saved.name}")
            messagebox.showinfo("Berhasil", f"PDF tersimpan di:\n{saved}")
        except Exception as exc:
            self.status_label.configure(text="Gagal mengonversi DOCX.")
            messagebox.showerror("Gagal Konversi DOCX", str(exc))