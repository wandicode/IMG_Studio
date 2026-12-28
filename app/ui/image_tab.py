# File: app/ui/image_tab.py
from __future__ import annotations
"""Koordinator tab pemrosesan dan penyimpanan TTD/gambar."""

from pathlib import Path
from tkinter import filedialog
import customtkinter as ctk
from PIL import Image

from app.services.image_ops import (
    load_image,
    remove_signature_bg,
    resize_image,
    rotate_image,
    save_image,
)
from app.ui.notifications import show_error, show_info, show_warning
from app.ui.image_tab_parts import ControlsPanel, PreviewPanel


class ImageTab(ctk.CTkFrame):
    """Koordinator tab TTD & Gambar: state, cache rotasi, debounce, reset, dan penyimpanan."""

    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master, fg_color="transparent")

        self.source_path: Path | None = None
        self.source_img: Image.Image | None = None
        self.processed_img: Image.Image | None = None
        self.rotation_cw: int = 0

        self._debounce_id: str | None = None
        # Cache hasil rotasi per (id gambar sumber, sudut) agar geser slider tidak memutar ulang.
        self._rotated_cache: Image.Image | None = None
        self._rotated_key: tuple[int, int] | None = None

        self._build_layout()

    def get_jpeg_quality(self) -> int:
        # Dipertahankan untuk kompatibilitas dengan DocTab di main_windows.py.
        return self.controls.get_jpeg_quality()

    def destroy(self) -> None:
        # Batalkan timer after() yang masih menggantung saat widget dihancurkan.
        if self._debounce_id is not None:
            try:
                self.after_cancel(self._debounce_id)
            except Exception:
                pass
            self._debounce_id = None
        super().destroy()

    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.controls = ControlsPanel(
            self,
            on_pick_file=self._on_pick_file,
            on_rotate_90=self._on_rotate_90,
            on_ttd_toggle=self._on_ttd_toggle,
            on_param_change=lambda: self._schedule_refresh(delay_ms=40),
            on_slider_change=self._on_slider_change,
            on_reset=self._on_reset_all,
            on_save=self._on_save,
        )
        self.controls.grid(row=0, column=0, sticky="nsew", padx=(0, 12), pady=4)

        self.preview = PreviewPanel(
            self,
            on_toggle_checker=lambda: None,
            on_save=self._on_save,
        )
        self.preview.grid(row=0, column=1, sticky="nsew", pady=4)

    def _on_reset_all(self) -> None:
        # Batalkan debounce tertunda agar tidak menimpa hasil reset ke nilai awal.
        if self._debounce_id is not None:
            try:
                self.after_cancel(self._debounce_id)
            except Exception:
                pass
            self._debounce_id = None

        self.rotation_cw = 0
        self._rotated_cache = None
        self._rotated_key = None
        self.controls.reset_defaults()

        # Render ulang hanya jika gambar sumber sudah dimuat; jika belum, biarkan UI tetap kosong.
        if self.source_img is not None:
            self._refresh_processing()

    def _on_ttd_toggle(self) -> None:
        self.controls.sync_ttd_state()
        self._schedule_refresh(delay_ms=20)

    def _on_pick_file(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Pilih Gambar",
            filetypes=[
                ("Gambar", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff"),
                ("Semua file", "*.*"),
            ],
        )
        if not file_path:
            return

        try:
            self.source_path = Path(file_path)
            self.source_img = load_image(self.source_path)
            self.rotation_cw = 0
            self._rotated_cache = None
            self._rotated_key = None
            self.controls.set_file_name(self.source_path.name)
            self._refresh_processing()
        except Exception as exc:
            show_error("Gagal Memuat Gambar", "Gambar belum dapat dibuka. Pilih format gambar yang valid.", self)

    def _on_rotate_90(self) -> None:
        if self.source_img is None:
            return
        self.rotation_cw = (self.rotation_cw + 90) % 360
        self._rotated_cache = None
        self._rotated_key = None
        self._refresh_processing()

    def _on_slider_change(self) -> None:
        if self.source_img is not None:
            self._schedule_refresh(delay_ms=110)

    def _schedule_refresh(self, delay_ms: int = 110) -> None:
        # Debounce mencegah pemrosesan beruntun saat slider/checkbox ditekan cepat.
        if self._debounce_id is not None:
            self.after_cancel(self._debounce_id)
            self._debounce_id = None
        self._debounce_id = self.after(delay_ms, self._run_debounced_refresh)

    def _run_debounced_refresh(self) -> None:
        self._debounce_id = None
        self._refresh_processing()

    def _get_rotated_source(self) -> Image.Image:
        assert self.source_img is not None
        key = (id(self.source_img), self.rotation_cw)
        if self._rotated_cache is None or self._rotated_key != key:
            self._rotated_cache = rotate_image(self.source_img, self.rotation_cw)
            self._rotated_key = key
        return self._rotated_cache

    def _process_pipeline(self, base_img: Image.Image, target_w: int | None) -> Image.Image:
        opts = self.controls.get_ttd_options()
        img = base_img
        if opts.remove_bg:
            img = remove_signature_bg(
                img,
                threshold=opts.threshold,
                feather=opts.feather,
                ink_mode=opts.ink_mode,
                bg_flatten=opts.bg_flatten,
                auto_trim=opts.auto_trim,
                clean_border_specks=opts.border_specks,
            )
        if target_w is not None:
            img = resize_image(img, width=target_w)
        return img

    def _refresh_processing(self) -> None:
        if self.source_img is None:
            return

        rotated = self._get_rotated_source()
        target_w = self.controls.get_target_width()

        # Proxy preview untuk gambar besar agar preview tetap ringan saat penyetelan.
        work_img = rotated
        if target_w is None and max(rotated.size) > 1200:
            work_img = resize_image(rotated, width=1200)

        preview_result = self._process_pipeline(work_img, target_w)
        self.processed_img = preview_result
        w, h = preview_result.size
        suffix = " • Pratinjau" if work_img is not rotated else ""
        self.preview.set_meta(
            f"Ukuran: {w} x {h} px{suffix}  •  Rotasi: {self.rotation_cw}°"
        )
        self.preview.render(preview_result)

    def _on_save(self) -> None:
        if self.source_img is None:
            show_warning("Belum Ada Hasil", "Pilih dan proses gambar terlebih dahulu.", self)
            return

        if self._debounce_id is not None:
            self.after_cancel(self._debounce_id)
            self._debounce_id = None

        # Proses ulang dari resolusi penuh (bukan proxy) agar hasil simpan tetap tajam.
        rotated = self._get_rotated_source()
        final_img = self._process_pipeline(rotated, self.controls.get_target_width())
        self.processed_img = final_img

        default_name = (
            f"{self.source_path.stem}_bersih.png"
            if self.source_path is not None
            else "hasil_ttd.png"
        )

        out_path = filedialog.asksaveasfilename(
            title="Simpan File Hasil",
            initialfile=default_name,
            defaultextension=".png",
            filetypes=[
                ("PNG Transparan", "*.png"),
                ("JPEG (Latar Putih)", "*.jpg *.jpeg"),
                ("WEBP", "*.webp"),
            ],
        )
        if not out_path:
            return

        dest = Path(out_path)
        fmt = dest.suffix.lstrip(".").upper() or "PNG"

        try:
            saved = save_image(
                final_img,
                dest,
                fmt=fmt,
                quality=self.get_jpeg_quality(),
            )
            size_kb = saved.stat().st_size / 1024
            show_info(
                "Tersimpan",
                f"File disimpan ke:\n{saved}\nUkuran: {size_kb:.1f} KB",
                self,
            )
        except Exception as exc:
            show_error("Gagal Menyimpan", "Hasil belum dapat disimpan. Coba pilih lokasi lain.", self)