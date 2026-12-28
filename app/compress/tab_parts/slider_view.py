# File: app/compress/tab_parts/slider_view.py
from __future__ import annotations
"""Sinkronisasi indikator target, zona Aman/Agresif, dan wrap panel."""

import customtkinter as ctk


class CompressTabSliderViewMixin:
    """Mixin sinkronisasi penanda zona Aman/Agresif, label batas, dan wrap teks kanan."""

    def _on_tick_configure(self, event: object) -> None:
        """Tunda redraw penanda saat widget resize agar posisi Aman stabil."""
        # Resize dapat memicu banyak event berturut-turut; debounce menjaga
        # garis dan teks Aman dihitung hanya setelah ukuran stabil.
        if self._tick_redraw_after_id is not None:
            try:
                self.after_cancel(self._tick_redraw_after_id)
            except Exception:
                pass
        self._tick_redraw_after_id = self.after(30, self._draw_safe_tick)

    def _draw_safe_tick(self) -> None:
        """Gambarkan garis dan teks Aman pada rentang target aktual."""
        self._tick_redraw_after_id = None
        canvas = self.safe_tick_canvas
        canvas.delete("all")

        parent_bg = "#1E1E24" if ctk.get_appearance_mode().lower() == "dark" else "#dbdbdb"
        canvas.configure(bg=parent_bg)

        w = canvas.winfo_width()
        if w <= 20:
            return

        # Kompensasi radius thumb CTkSlider agar posisi garis selaras dengan track.
        pad = 10
        usable_w = max(1, w - (pad * 2))
        track_y = 3
        canvas.create_line(pad, track_y, w - pad, track_y, fill="#555555", width=1)

        if (
            self.bounds is None
            or not self.bounds.can_compress
            or self.bounds.control_mode != "slider_bytes"
        ):
            return

        min_b = self.bounds.min_bytes
        max_b = self.bounds.max_bytes
        if max_b <= min_b:
            return

        safe_b = self.bounds.safe_min_bytes or min_b
        ratio = (safe_b - min_b) / float(max_b - min_b)
        ratio = max(0.0, min(1.0, ratio))
        x = pad + (ratio * usable_w)

        tick_color = "#f59e0b"
        canvas.create_line(x, 0, x, 11, fill=tick_color, width=2)
        text_id = canvas.create_text(
            0,
            14,
            text="Aman • informatif",
            fill=tick_color,
            font=("Segoe UI", 8, "bold"),
            anchor="n",
        )
        bbox = canvas.bbox(text_id)
        if bbox is not None:
            text_width = max(1, bbox[2] - bbox[0])
            half_width = text_width / 2.0
            if text_width >= w:
                label_x = w / 2.0
            else:
                margin = 2
                label_x = min(
                    max(x, half_width + margin),
                    w - half_width - margin,
                )
            canvas.coords(text_id, label_x, 14)

    def _on_right_configure(self, event: object) -> None:
        """Tunda pembaruan wrap teks hingga ukuran panel kanan selesai berubah."""
        # Debounce pembaruan wraplength panel kanan saat jendela diubah ukurannya.
        if self._right_wrap_after_id is not None:
            try:
                self.after_cancel(self._right_wrap_after_id)
            except Exception:
                pass
        self._right_wrap_after_id = self.after(60, self._apply_right_wraplength)

    def _apply_right_wraplength(self) -> None:
        # Lebar kartu berubah bersamaan resize jendela, jadi wrap dihitung dari
        # ukuran aktual agar path dan catatan tidak melewati batas kartu.
        self._right_wrap_after_id = None
        width = self.right.winfo_width()
        wrap = max(160, width - 32) if width > 80 else 320
        self.meta_label.configure(wraplength=wrap)
        self.loading_status_label.configure(wraplength=max(180, wrap - 24))
        self.result_label.configure(wraplength=wrap)
        if hasattr(self, "empty_result_label"):
            self.empty_result_label.configure(wraplength=max(160, wrap))

    def _update_bounds_label(self, target_bytes: int) -> None:
        if self.bounds is None:
            return
        safe_min = self.bounds.safe_min_bytes or self.bounds.min_bytes
        is_aggressive = target_bytes < safe_min
        zone_text = "AGRESIF (risiko gambar/kualitas)" if is_aggressive else "AMAN"

        self.bounds_label.configure(
            text=(
                f"Min: {self._format_size(self.bounds.min_bytes)}  •  "
                f"Aman ≥ {self._format_size(safe_min)}  •  "
                f"Target: {self._format_size(target_bytes)}  •  "
                f"Max: {self._format_size(self.bounds.max_bytes)}  [{zone_text}]"
            ),
            text_color=("#EA580C", "#FDBA74") if is_aggressive else "gray75",
            wraplength=max(240, self.winfo_width() - 32),
        )
        if is_aggressive:
            self.notice_label.configure(
                text=(
                    f"Target di bawah batas aman ({self._format_size(safe_min)}). "
                    f"Tetap bisa dikompres, tapi gambar/detail berisiko turun."
                )
            )
        else:
            self.notice_label.configure(
                text="Penanda Aman membantu memilih ukuran hasil yang seimbang.",
                wraplength=max(240, self.winfo_width() - 32),
            )