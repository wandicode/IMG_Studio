# File: app/ui/image_tab_parts/controls_panel.py
from __future__ import annotations
"""Panel kontrol pemrosesan TTD, slider, dan tombol aksi."""

from collections.abc import Callable
from dataclasses import dataclass
import customtkinter as ctk

from app.ui.theme_orange import (
    CARD_BG,
    HAIRLINE_BORDER,
    style_checkbox,
    style_option_menu,
    style_primary_button,
    style_secondary_button,
    style_slider,
)


@dataclass(slots=True)
class TtdOptions:
    """Kumpulan parameter pemrosesan TTD yang dibaca dari panel kontrol."""

    remove_bg: bool
    bg_flatten: bool
    border_specks: bool
    auto_trim: bool
    threshold: int
    feather: float
    ink_mode: str


class ControlsPanel(ctk.CTkScrollableFrame):
    """Panel kontrol kiri: pemilihan file, rotasi, opsi TTD, lebar, kualitas, dan reset."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        on_pick_file: Callable[[], None],
        on_rotate_90: Callable[[], None],
        on_ttd_toggle: Callable[[], None],
        on_param_change: Callable[[], None],
        on_slider_change: Callable[[], None],
        on_reset: Callable[[], None],
        on_save: Callable[[], None],
    ) -> None:
        super().__init__(
            master,
            width=305,
            corner_radius=12,
            fg_color=CARD_BG,
            border_width=1,
            border_color=HAIRLINE_BORDER,
        )

        # Simpan callback aksi agar panel tetap terpisah dari logika state di ImageTab.
        self._on_pick_file = on_pick_file
        self._on_rotate_90 = on_rotate_90
        self._on_ttd_toggle = on_ttd_toggle
        self._on_param_change = on_param_change
        self._on_slider_change = on_slider_change
        self._on_reset = on_reset
        self._on_save = on_save

        self._build()
        self.sync_ttd_state()

    def _build(self) -> None:
        header = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        header.pack(fill="x", padx=16, pady=(14, 10))
        ctk.CTkLabel(
            header,
            text="◆",
            text_color="#EA580C",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(side="left", padx=(0, 8))
        title_group = ctk.CTkFrame(header, fg_color="transparent")
        title_group.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            title_group,
            text="Sumber TTD & Gambar",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_group,
            text="Pilih file dan atur pemrosesan TTD",
            text_color="gray70",
            font=ctk.CTkFont(size=11),
        ).pack(anchor="w")

        pick_btn = ctk.CTkButton(
            self,
            text="Pilih File Gambar",
            command=self._on_pick_file,
        )
        style_primary_button(pick_btn)
        pick_btn.pack(fill="x", padx=16, pady=(0, 8))

        rotate_btn = ctk.CTkButton(
            self,
            text="Putar 90°",
            command=self._on_rotate_90,
        )
        # Tombol sekunder (outline) agar tidak bersaing dengan aksi utama.
        style_secondary_button(rotate_btn)
        rotate_btn.pack(fill="x", padx=16, pady=(0, 10))

        self.file_label = ctk.CTkLabel(
            self,
            text="Belum ada file dipilih",
            wraplength=265,
            justify="left",
            text_color="gray75",
        )
        self.file_label.pack(padx=16, pady=(0, 12), anchor="w")

        ctk.CTkLabel(
            self,
            text="Pemrosesan TTD",
            font=ctk.CTkFont(weight="bold"),
        ).pack(padx=16, pady=(4, 6), anchor="w")

        self.remove_bg_var = ctk.BooleanVar(value=True)
        remove_bg_chk = ctk.CTkCheckBox(
            self,
            text="Hapus BG kertas polos (PNG)",
            variable=self.remove_bg_var,
            command=self._on_ttd_toggle,
        )
        style_checkbox(remove_bg_chk)
        remove_bg_chk.pack(padx=16, pady=(0, 8), anchor="w")

        self.bg_flatten_var = ctk.BooleanVar(value=True)
        self.bg_flatten_chk = ctk.CTkCheckBox(
            self,
            text="Ratakan bayangan kertas",
            variable=self.bg_flatten_var,
            command=self._on_param_change,
        )
        style_checkbox(self.bg_flatten_chk)
        self.bg_flatten_chk.pack(padx=16, pady=(0, 8), anchor="w")

        self.border_specks_var = ctk.BooleanVar(value=True)
        self.border_specks_chk = ctk.CTkCheckBox(
            self,
            text="Hapus noda tepi",
            variable=self.border_specks_var,
            command=self._on_param_change,
        )
        style_checkbox(self.border_specks_chk)
        self.border_specks_chk.pack(padx=16, pady=(0, 8), anchor="w")

        self.auto_trim_var = ctk.BooleanVar(value=True)
        self.auto_trim_chk = ctk.CTkCheckBox(
            self,
            text="Crop area TTD otomatis",
            variable=self.auto_trim_var,
            command=self._on_param_change,
        )
        style_checkbox(self.auto_trim_chk)
        self.auto_trim_chk.pack(padx=16, pady=(0, 10), anchor="w")

        self.threshold_label = ctk.CTkLabel(self, text="Threshold: 185")
        self.threshold_label.pack(padx=16, anchor="w")
        self.threshold_slider = ctk.CTkSlider(
            self,
            from_=40,
            to=245,
            number_of_steps=205,
            command=self._handle_slider,
        )
        style_slider(self.threshold_slider)
        self.threshold_slider.set(185)
        self.threshold_slider.pack(fill="x", padx=16, pady=(0, 10))

        self.feather_label = ctk.CTkLabel(self, text="Feather tepi: 0.6")
        self.feather_label.pack(padx=16, anchor="w")
        self.feather_slider = ctk.CTkSlider(
            self,
            from_=0.0,
            to=3.0,
            number_of_steps=30,
            command=self._handle_slider,
        )
        style_slider(self.feather_slider)
        self.feather_slider.set(0.6)
        self.feather_slider.pack(fill="x", padx=16, pady=(0, 10))

        ctk.CTkLabel(self, text="Warna tinta").pack(padx=16, anchor="w")
        self.ink_menu = ctk.CTkOptionMenu(
            self,
            values=["original", "black", "blue"],
            command=lambda _: self._on_param_change(),
        )
        style_option_menu(self.ink_menu)
        self.ink_menu.set("original")
        self.ink_menu.pack(fill="x", padx=16, pady=(4, 14))

        ctk.CTkLabel(
            self,
            text="Ukuran & Kompresi",
            font=ctk.CTkFont(weight="bold"),
        ).pack(padx=16, pady=(4, 6), anchor="w")

        self.width_entry = ctk.CTkEntry(
            self,
            placeholder_text="Lebar px (kosong = asli)",
        )
        self.width_entry.pack(fill="x", padx=16, pady=(0, 10))
        # Tekan Enter agar perubahan lebar langsung diproses tanpa menunggu debounce.
        self.width_entry.bind("<Return>", lambda _: self._on_param_change())

        self.quality_label = ctk.CTkLabel(self, text="Kualitas JPG/WEBP: 85")
        self.quality_label.pack(padx=16, anchor="w")
        self.quality_slider = ctk.CTkSlider(
            self,
            from_=30,
            to=95,
            number_of_steps=65,
            command=self._handle_slider,
        )
        style_slider(self.quality_slider)
        self.quality_slider.set(85)
        self.quality_slider.pack(fill="x", padx=16, pady=(0, 14))

        # Tombol Reset menggantikan "Terapkan Ulang" untuk mengembalikan semua parameter ke awal.
        reset_btn = ctk.CTkButton(
            self,
            text="Reset",
            command=self._on_reset,
        )
        style_secondary_button(reset_btn)
        reset_btn.pack(fill="x", padx=16, pady=(0, 8))

        save_btn = ctk.CTkButton(
            self,
            text="Simpan Hasil...",
            command=self._on_save,
        )
        style_primary_button(save_btn)
        save_btn.pack(fill="x", padx=16, pady=(0, 16))

    def reset_defaults(self) -> None:
        """Kembalikan seluruh kontrol TTD, ukuran, dan kualitas ke nilai awal."""
        # Aktifkan kembali flag TTD utama lebih dulu sebelum menyinkronkan status widget anak.
        self.remove_bg_var.set(True)
        self.bg_flatten_var.set(True)
        self.border_specks_var.set(True)
        self.auto_trim_var.set(True)

        self.threshold_slider.set(185)
        self.feather_slider.set(0.6)
        self.ink_menu.set("original")

        self.width_entry.delete(0, "end")
        self.quality_slider.set(85)

        # Perbarui label secara eksplisit karena .set() pada CTkSlider tidak memicu command.
        self.threshold_label.configure(text="Threshold: 185")
        self.feather_label.configure(text="Feather tepi: 0.6")
        self.quality_label.configure(text="Kualitas JPG/WEBP: 85")
        self.sync_ttd_state()

    def _handle_slider(self, _value: float) -> None:
        # Perbarui label numerik langsung saat digeser agar respons terasa instan.
        self.threshold_label.configure(text=f"Threshold: {int(self.threshold_slider.get())}")
        self.feather_label.configure(
            text=f"Feather tepi: {round(float(self.feather_slider.get()), 1)}"
        )
        self.quality_label.configure(text=f"Kualitas JPG/WEBP: {self.get_jpeg_quality()}")
        self._on_slider_change()

    def sync_ttd_state(self) -> None:
        # Nonaktifkan kontrol TTD saat mode hapus BG dimatikan agar tidak membingungkan.
        state = "normal" if self.remove_bg_var.get() else "disabled"
        for widget in (
            self.bg_flatten_chk,
            self.border_specks_chk,
            self.auto_trim_chk,
            self.threshold_slider,
            self.feather_slider,
            self.ink_menu,
        ):
            widget.configure(state=state)

    def set_file_name(self, name: str) -> None:
        self.file_label.configure(text=name)

    def get_ttd_options(self) -> TtdOptions:
        return TtdOptions(
            remove_bg=self.remove_bg_var.get(),
            bg_flatten=self.bg_flatten_var.get(),
            border_specks=self.border_specks_var.get(),
            auto_trim=self.auto_trim_var.get(),
            threshold=int(self.threshold_slider.get()),
            feather=float(self.feather_slider.get()),
            ink_mode=self.ink_menu.get(),
        )

    def get_target_width(self) -> int | None:
        raw = self.width_entry.get().strip()
        if not raw:
            return None
        try:
            val = int(raw)
            return val if val > 0 else None
        except ValueError:
            return None

    def get_jpeg_quality(self) -> int:
        return int(self.quality_slider.get())