# File: app/compress/tab_parts/controller.py
from __future__ import annotations
"""Kontrol pemilihan file, thread kompresi, dan penyelesaian hasil."""

import threading
from tkinter import filedialog

from app.compress.ops import (
    CATEGORY_EXTS,
    CompressResult,
    compress_file,
    format_size,
    inspect_compress_bounds,
)
from app.ui.notifications import show_error, show_info


class CompressTabControllerMixin:
    """Mixin logika interaksi, status sibuk/loading, dan eksekusi kompresi async."""

    @staticmethod
    def _format_size(num_bytes: int) -> str:
        """Jembatan helper ukuran agar mixin lain bisa memformat byte tanpa import melingkar."""
        return format_size(num_bytes)

    def _set_busy_ui(self, busy: bool, status_text: str = "") -> None:
        """Aktifkan/nonaktifkan kontrol UI dan tampilkan bar loading saat kompresi berjalan."""
        # Kunci kontrol utama selama thread kompresi berjalan agar input tidak berubah.
        self._busy = busy
        ctrl_state = "disabled" if busy else "normal"

        self.category_menu.configure(state=ctrl_state)
        self.pick_btn.configure(state=ctrl_state)
        # Checkbox fallback DOCX hanya aktif saat idle dan kategori yang dipilih memang DOCX.
        self.docx_fallback_chk.configure(
            state="disabled" if (busy or self.category_menu.get() != "DOCX") else "normal"
        )

        if busy:
            if hasattr(self, "empty_result_label"):
                self.empty_result_label.pack_forget()
            self.target_slider.configure(state="disabled")
            self.zip_slider.configure(state="disabled")
            self.compress_btn.configure(state="disabled", text="Sedang Memproses...")
            self.loading_status_label.configure(
                text=status_text or "Sedang memproses kompresi, mohon tunggu..."
            )
            # Tampilkan panel loading tepat di atas hasil agar status terlihat tanpa scroll jauh.
            if not self.loading_frame.winfo_ismapped():
                self.loading_frame.pack(
                    fill="x",
                    padx=16,
                    pady=(0, 12),
                    before=self.result_label,
                )
            self.loading_bar.start()
        else:
            self.loading_bar.stop()
            self.loading_frame.pack_forget()
            self.compress_btn.configure(text="Kompres & Simpan...")

            # Pulihkan status slider sesuai mode kontrol file yang sedang dimuat.
            has_bounds = self.bounds is not None and self.bounds.can_compress
            self.compress_btn.configure(state="normal" if has_bounds else "disabled")
            if has_bounds and self.bounds is not None:
                if self.bounds.control_mode == "zip_level":
                    self.zip_slider.configure(state="normal")
                else:
                    self.target_slider.configure(state="normal")

    def _sync_category_options(self, category: str) -> None:
        """Tampilkan atau sembunyikan opsi khusus kategori (saat ini fallback DOCX -> PDF)."""
        if category == "DOCX":
            self.docx_fallback_chk.configure(state="normal" if not self._busy else "disabled")
            if not self.docx_fallback_chk.winfo_ismapped():
                self.docx_fallback_chk.pack(
                    padx=16,
                    pady=(0, 14),
                    anchor="w",
                    before=self.compress_btn,
                )
        else:
            # Reset flag fallback agar tidak terbawa ke kategori non-DOCX.
            self.docx_fallback_var.set(False)
            self.docx_fallback_chk.configure(state="disabled")
            self.docx_fallback_chk.pack_forget()

    def _on_category_change(self, value: str) -> None:
        """Reset state file & batas saat pengguna mengganti kategori kompresi."""
        if self._busy:
            return
        self.bounds = None
        self._sync_category_options(value)
        self.file_label.configure(text="Belum ada file dipilih")
        self.meta_label.configure(text="Metadata: -")
        self.target_slider.configure(state="disabled")
        self.zip_slider.configure(state="disabled")
        self.zip_level_label.pack_forget()
        self.zip_slider.pack_forget()
        self.compress_btn.configure(state="disabled")
        self.bounds_label.configure(
            text="Min: -  •  Aman ≥ -  •  Target: -  •  Max: -",
            text_color="gray75",
        )
        self.notice_label.configure(
            text="Jenis file diubah. Silakan pilih file sesuai kategori."
        )
        self._draw_safe_tick()

    def _filetypes_for_category(self, category: str) -> list[tuple[str, str]]:
        """Susun filter ekstensi untuk dialog pilih/simpan file sesuai kategori."""
        exts = CATEGORY_EXTS.get(category, (".*",))
        pattern = " ".join(f"*{e}" for e in exts)
        return [(category, pattern), ("Semua file", "*.*")]

    def _on_pick_file(self) -> None:
        """Pilih file sumber, inspeksi batas kompresi, lalu siapkan kontrol target."""
        if self._busy:
            return
        category = self.category_menu.get()
        self._sync_category_options(category)
        file_path = filedialog.askopenfilename(
            title=f"Pilih File ({category})",
            filetypes=self._filetypes_for_category(category),
        )
        if not file_path:
            return

        try:
            bounds = inspect_compress_bounds(file_path, category)
        except Exception as exc:
            show_error("Gagal Membaca File", "File belum dapat dibaca. Pilih file lain atau periksa file sumber.", self)
            return

        self.bounds = bounds
        self.file_label.configure(
            text=f"{bounds.path.name} ({format_size(bounds.orig_bytes)})",
            wraplength=max(240, self.winfo_width() - 32),
        )
        if bounds.category == "PDF":
            metadata = f"{bounds.page_count} halaman • Ukuran asli {format_size(bounds.orig_bytes)}"
        elif bounds.dimensions:
            metadata = f"{bounds.dimensions[0]}×{bounds.dimensions[1]} px • Ukuran asli {format_size(bounds.orig_bytes)}"
        else:
            metadata = f"Ukuran asli {format_size(bounds.orig_bytes)}"
        self.meta_label.configure(text=f"Informasi: {metadata}")
        self.notice_label.configure(
            text="File siap diproses. Geser target untuk memilih ukuran hasil."
            if bounds.can_compress
            else "File ini sudah mendekati batas terkecil dan belum dapat dikompres lebih kecil.",
            wraplength=max(240, self.winfo_width() - 32),
        )
        self.result_label.configure(
            text="Siap dikompres." if bounds.can_compress else bounds.notice
        )

        # Sembunyikan kontrol ZIP terlebih dahulu agar tidak tertinggal dari file sebelumnya.
        self.zip_level_label.pack_forget()
        self.zip_slider.pack_forget()

        if not bounds.can_compress:
            self.target_slider.configure(state="disabled")
            self.compress_btn.configure(state="disabled")
            self.bounds_label.configure(
                text=f"Terkunci di {format_size(bounds.orig_bytes)} (tidak bisa ditekan lagi)",
                text_color="gray75",
            )
            self._draw_safe_tick()
            show_info(
                "Tidak Bisa Dikompres Lebih Kecil",
                "Ukuran file ini sudah mendekati batas minimum.",
                self,
            )
            return

        if bounds.control_mode == "zip_level":
            self.target_slider.configure(state="disabled")
            self.zip_level_label.pack(padx=16, anchor="w", before=self.compress_btn)
            self.zip_slider.pack(fill="x", padx=16, pady=(4, 12), before=self.compress_btn)
            self.zip_slider.configure(state="normal")
            self.bounds_label.configure(
                text=f"Est. ZIP: {format_size(bounds.min_bytes)} – {format_size(bounds.max_bytes)}",
                text_color="gray75",
            )
        else:
            # Konversi byte ke KB dan batasi jumlah step agar slider tetap halus di file besar.
            min_kb = max(1, bounds.min_bytes // 1024)
            max_kb = max(min_kb + 1, bounds.max_bytes // 1024)
            default_kb = max(min_kb, min(max_kb, bounds.default_target_bytes // 1024))
            steps = max(1, min(400, max_kb - min_kb))

            self.target_slider.configure(
                from_=min_kb,
                to=max_kb,
                number_of_steps=steps,
                state="normal",
            )
            self.target_slider.set(default_kb)
            self._update_bounds_label(default_kb * 1024)

        self._draw_safe_tick()
        self.compress_btn.configure(state="normal")

    def _on_slider_change(self, value: float) -> None:
        """Perbarui label zona Aman/Agresif secara real-time saat slider digeser."""
        if self.bounds is None or not self.bounds.can_compress:
            return
        self._update_bounds_label(int(value) * 1024)

    def _on_zip_change(self, value: float) -> None:
        """Perbarui label level kompresi ZIP (1–9) saat slider ZIP digeser."""
        self.zip_level_label.configure(text=f"Level Kompres ZIP (TXT): {int(value)}")

    def _on_compress(self) -> None:
        """Validasi target dan mulai worker; alasan teknis disimpan oleh worker,
        sedangkan panel hanya menampilkan ukuran, status, dan lokasi hasil."""
        if self._busy or self.bounds is None:
            return
        if not self.bounds.can_compress:
            show_info("Info", "File belum dapat dikompres lebih kecil.", self)
            return

        bounds = self.bounds
        src = bounds.path
        # Nama sumber mungkin sudah menyimpan sufiks hasil sebelumnya;
        # normalisasi mencegah rangkaian "_kompres" dan titik ganda.
        stem = src.stem.rstrip(". ")
        while stem.lower().endswith("_kompres"):
            stem = stem[:-8].rstrip(". _")
        if bounds.control_mode == "zip_level":
            initial_name = f"{stem}_kompres.zip"
            filetypes = [("ZIP Archive", "*.zip")]
            default_ext = ".zip"
            target_bytes: int | None = None
        else:
            ext = src.suffix.lower() or ".bin"
            initial_name = f"{stem}_kompres{ext}"
            filetypes = [(bounds.category, f"*{ext}"), ("Semua file", "*.*")]
            default_ext = ext
            target_bytes = int(self.target_slider.get()) * 1024

        out_path = filedialog.asksaveasfilename(
            title="Simpan File Hasil Kompres",
            initialfile=initial_name,
            defaultextension=default_ext,
            filetypes=filetypes,
        )
        if not out_path:
            return

        zip_level = int(self.zip_slider.get())
        allow_fallback = bounds.category == "DOCX" and self.docx_fallback_var.get()

        # Susun pesan tahap proses agar pengguna tahu strategi kompresi yang sedang jalan.
        if bounds.category == "PDF":
            stage_text = "Sedang mengompres PDF..."
        elif bounds.category == "DOCX":
            stage_text = (
                "Sedang mengompres dokumen DOCX..."
                if allow_fallback
                else "Sedang mengompres dokumen DOCX..."
            )
        elif bounds.category == "TXT":
            stage_text = f"Sedang mengarsipkan TXT ke ZIP (level {zip_level})..."
        else:
            stage_text = f"Sedang mengompres {bounds.category}..."

        self._set_busy_ui(True, stage_text)

        def _worker() -> None:
            # Proses kompresi berat dijaga di worker agar jendela tetap responsif;
            # pembaruan widget dikembalikan ke main thread oleh metode after().
            try:
                res = compress_file(
                    bounds=bounds,
                    output_path=out_path,
                    target_bytes=target_bytes,
                    zip_level=zip_level,
                    allow_docx_pdf_fallback=allow_fallback,
                )
                # Kembalikan pembaruan UI ke main thread agar aman di Tkinter/CustomTkinter.
                self.after(0, lambda r=res: self._finish_compress(r, None))
            except Exception as exc:
                self.after(0, lambda e=exc: self._finish_compress(None, e))

        # Daemon thread agar aplikasi tetap bisa keluar bersih jika jendela ditutup saat proses.
        threading.Thread(target=_worker, daemon=True).start()

    def _finish_compress(
        self,
        res: CompressResult | None,
        error: Exception | None,
    ) -> None:
        """Tutup indikator loading dan tampilkan ringkasan hasil atau pesan error di main thread."""
        if not self.winfo_exists():
            return
        self._set_busy_ui(False)

        if error is not None or res is None:
            self.result_label.configure(text="Gagal dikompres. Coba pilih file atau target lain.")
            self._apply_right_wraplength()
            show_error("Gagal Kompres", "Proses kompresi belum selesai. Silakan coba lagi.", self)
            return

        ratio = (res.final_bytes / res.orig_bytes * 100.0) if res.orig_bytes else 100.0
        if res.kept_original_guard:
            summary = (
                f"File asli dipertahankan: {format_size(res.orig_bytes)}\n"
                "Tidak ada versi lebih kecil yang cocok."
            )
        else:
            summary = (
                f"Tersimpan di:\n{res.output_path}\n"
                f"Asli: {format_size(res.orig_bytes)}  •  "
                f"Hasil: {format_size(res.final_bytes)} ({ratio:.1f}%)"
            )
        self.result_label.configure(text=summary)
        if hasattr(self, "empty_result_label"):
            self.empty_result_label.pack_forget()
        self._apply_right_wraplength()
        show_info("Selesai", summary, self)