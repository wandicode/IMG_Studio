# File: app/ui/doc_tab_parts/img_to_pdf_card.py
from __future__ import annotations
"""Card UI untuk menggabungkan gambar menjadi PDF."""

from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog
import customtkinter as ctk

from app.services.doc_ops import images_to_pdf
from app.ui.notifications import show_error, show_info, show_warning
from .common import (
    open_folder,
    style_checkbox,
    style_folder_button,
    style_option_menu,
    style_primary_button,
    style_secondary_button,
)


class ImgToPdfCard(ctk.CTkFrame):
    """Card gabungan gambar menjadi satu PDF dan pratinjau daftar."""
    def __init__(self, master: ctk.CTkBaseClass, quality_provider: Callable[[], int]) -> None:
        super().__init__(master, corner_radius=12)
        # Callback kualitas dari tab utama agar kompresi PDF konsisten dengan fitur lain.
        self._quality_provider = quality_provider
        # Menyimpan urutan file gambar terpilih; urutan list = urutan halaman PDF.
        self._image_paths: list[Path] = []
        # Menyimpan folder PDF terakhir untuk mengaktifkan tombol "Buka Folder".
        self._last_dir: Path | None = None
        self._build()

    def _build(self) -> None:
        # Kolom 0 dibuat fleksibel (weight=1), kolom 1 menampung tombol aksi sekunder berukuran tetap.
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text="Gambar (JPG / PNG / WEBP) → PDF",
            font=ctk.CTkFont(size=17, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, padx=18, pady=(18, 2), sticky="w")

        ctk.CTkLabel(
            self,
            text="Gabungkan beberapa gambar menjadi satu file PDF.",
            text_color="gray75",
        ).grid(row=1, column=0, columnspan=2, padx=18, pady=(0, 12), sticky="w")

        pick_btn = ctk.CTkButton(self, text="Pilih Gambar...", command=self._on_pick)
        style_primary_button(pick_btn)
        pick_btn.grid(row=2, column=0, sticky="ew", padx=(18, 8), pady=(0, 8))

        clear_btn = ctk.CTkButton(
            self,
            text="Bersihkan",
            width=110,
            command=self._on_clear,
        )
        style_secondary_button(clear_btn)
        clear_btn.grid(row=2, column=1, sticky="e", padx=(0, 18), pady=(0, 8))

        # Sembunyikan textbox saat kosong agar tidak makan ruang; muncul & meluas saat ada file.
        self.images_box = ctk.CTkTextbox(self, height=48, corner_radius=8)
        self.images_box.grid(row=3, column=0, columnspan=2, sticky="ew", padx=18, pady=(0, 6))
        self.images_box.grid_remove()

        self.info_label = ctk.CTkLabel(self, text="Belum ada gambar dipilih", text_color="gray75")
        self.info_label.grid(row=4, column=0, columnspan=2, padx=18, pady=(0, 12), sticky="w")

        ctk.CTkLabel(self, text="Ukuran Kertas").grid(row=5, column=0, columnspan=2, padx=18, sticky="w")
        # Opsi ukuran kertas diteruskan ke PAGE_SIZES_PT di doc_ops.py.
        self.page_size_menu = ctk.CTkOptionMenu(self, values=["A4", "LETTER", "F4"])
        style_option_menu(self.page_size_menu)
        self.page_size_menu.set("A4")
        self.page_size_menu.grid(row=6, column=0, columnspan=2, sticky="ew", padx=18, pady=(4, 12))

        # Memutar orientasi halaman otomatis jika lebar gambar melebihi tinggi.
        self.landscape_auto_var = ctk.BooleanVar(value=True)
        landscape_chk = ctk.CTkCheckBox(
            self,
            text="Auto-landscape untuk foto melebar",
            variable=self.landscape_auto_var,
        )
        style_checkbox(landscape_chk)
        landscape_chk.grid(row=7, column=0, columnspan=2, padx=18, pady=(0, 14), sticky="w")

        self.status_label = ctk.CTkLabel(
            self,
            text="Siap mengekspor.",
            text_color="gray70",
            wraplength=700,
            justify="left",
        )
        self.status_label.grid(row=8, column=0, columnspan=2, padx=18, pady=(0, 10), sticky="w")

        export_btn = ctk.CTkButton(self, text="Ekspor ke PDF...", height=40, command=self._on_export)
        style_primary_button(export_btn)
        export_btn.grid(row=9, column=0, sticky="ew", padx=(18, 8), pady=(0, 18))

        # Tetap disabled sampai ekspor pertama sukses agar user tidak membuka folder kosong/lama.
        self.open_btn = ctk.CTkButton(
            self,
            text="Buka Folder",
            width=120,
            state="disabled",
            command=lambda: open_folder(self._last_dir),
        )
        style_folder_button(self.open_btn)
        self.open_btn.grid(row=9, column=1, sticky="e", padx=(0, 18), pady=(0, 18))

    def _refresh_preview(self) -> None:
        # Jika daftar dikosongkan, lepas dari grid agar card kembali ringkas.
        if not self._image_paths:
            self.images_box.grid_remove()
            return

        # Hitung tinggi dinamis per baris, dibatasi 280px agar scrollbar internal tetap nyaman.
        dynamic_h = max(56, min(280, len(self._image_paths) * 24 + 16))
        self.images_box.configure(height=dynamic_h, state="normal")
        self.images_box.delete("1.0", "end")
        self.images_box.insert(
            "1.0", "\n".join(f"{i + 1}. {p.name}" for i, p in enumerate(self._image_paths))
        )
        # Kunci kembali ke read-only agar user tidak sengaja mengedit daftar nama file.
        self.images_box.configure(state="disabled")
        self.images_box.grid()

    def _on_pick(self) -> None:
        # Sertakan .webp selain .png/.jpg/.jpeg sesuai dukungan images_to_pdf.
        files = filedialog.askopenfilenames(
            title="Pilih Gambar untuk PDF",
            filetypes=[("Gambar (JPG/PNG/WEBP)", "*.png *.jpg *.jpeg *.webp"), ("Semua file", "*.*")],
        )
        if not files:
            return
        self._image_paths = [Path(f) for f in files]
        self._refresh_preview()
        self.info_label.configure(text=f"{len(self._image_paths)} file siap digabung")
        self.status_label.configure(text="Siap mengekspor.")

    def _on_clear(self) -> None:
        self._image_paths.clear()
        self._refresh_preview()
        self.info_label.configure(text="Belum ada gambar dipilih")
        self.status_label.configure(text="Daftar dikosongkan.")

    def _on_export(self) -> None:
        if not self._image_paths:
            show_warning("Belum Ada Gambar", "Pilih minimal satu gambar terlebih dahulu.", self)
            return
        out_path = filedialog.asksaveasfilename(
            title="Simpan PDF",
            initialfile="gabungan_gambar.pdf",
            defaultextension=".pdf",
            filetypes=[("PDF Document", "*.pdf")],
        )
        if not out_path:
            return
        try:
            saved = images_to_pdf(
                self._image_paths,
                out_path,
                page_size=self.page_size_menu.get(),
                landscape_auto=self.landscape_auto_var.get(),
                jpeg_quality=self._quality_provider(),
            )
            # Update direktori hasil dan aktifkan tombol Buka Folder setelah file benar-benar tersimpan.
            self._last_dir = saved.parent
            self.open_btn.configure(state="normal")
            self.status_label.configure(text=f"Tersimpan: {saved.name}")
            show_info("Berhasil", f"PDF tersimpan di:\n{saved}", self)
        except Exception as exc:
            self.status_label.configure(text="Gagal mengekspor PDF.")
            show_error("Gagal Ekspor PDF", "Gambar belum dapat digabung menjadi PDF. Coba pilih file lain.", self)