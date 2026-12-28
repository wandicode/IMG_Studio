from __future__ import annotations
"""Panel kiri sumber TTD dan kontrol ukuran/rotasi/opacity."""

from collections.abc import Callable
from pathlib import Path

import customtkinter as ctk

from app.ui.theme_orange import (
    CARD_BG,
    HAIRLINE_BORDER,
    style_option_menu,
    style_primary_button,
    style_secondary_button,
    style_slider,
)


class LeftControlsPanel(ctk.CTkFrame):
    """Panel kiri untuk membuka PDF dan memilih serta mengatur TTD."""

    def __init__(
        self,
        master,
        *,
        on_open_pdf: Callable[[], None],
        on_internal_signature: Callable[[str], None],
        on_external_signature: Callable[[], None],
        on_width_change: Callable[[float], None],
        on_rotation_change: Callable[[str], None],
        on_opacity_change: Callable[[float], None],
    ) -> None:
        super().__init__(
            master,
            width=250,
            corner_radius=12,
            fg_color=CARD_BG,
            border_width=1,
            border_color=HAIRLINE_BORDER,
        )
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text="Sumber TTD",
            font=ctk.CTkFont(size=15, weight="bold"),
        ).grid(row=0, column=0, padx=16, pady=(14, 8), sticky="w")

        open_btn = ctk.CTkButton(self, text="Buka PDF", command=on_open_pdf)
        style_primary_button(open_btn)
        open_btn.grid(row=1, column=0, padx=16, pady=(0, 12), sticky="ew")

        self.internal_menu = ctk.CTkOptionMenu(
            self,
            values=["Tidak ada TTD internal"],
            command=on_internal_signature,
        )
        style_option_menu(self.internal_menu)
        self.internal_menu.grid(row=2, column=0, padx=16, pady=(0, 8), sticky="ew")

        external_btn = ctk.CTkButton(
            self,
            text="Pilih PNG Eksternal",
            command=on_external_signature,
        )
        style_secondary_button(external_btn)
        external_btn.grid(row=3, column=0, padx=16, pady=(0, 12), sticky="ew")

        ctk.CTkLabel(self, text="Ukuran").grid(
            row=4, column=0, padx=16, pady=(4, 2), sticky="w"
        )
        self.width_slider = ctk.CTkSlider(
            self,
            from_=40,
            to=500,
            number_of_steps=46,
            command=on_width_change,
        )
        style_slider(self.width_slider)
        self.width_slider.set(160)
        self.width_slider.grid(row=5, column=0, padx=16, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(self, text="Rotasi").grid(
            row=6, column=0, padx=16, pady=(4, 2), sticky="w"
        )
        self.rotation_menu = ctk.CTkOptionMenu(
            self,
            values=["0°", "90°", "180°", "270°"],
            command=on_rotation_change,
        )
        style_option_menu(self.rotation_menu)
        self.rotation_menu.set("0°")
        self.rotation_menu.grid(row=7, column=0, padx=16, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(self, text="Opacity").grid(
            row=8, column=0, padx=16, pady=(4, 2), sticky="w"
        )
        self.opacity_slider = ctk.CTkSlider(
            self,
            from_=20,
            to=100,
            number_of_steps=16,
            command=on_opacity_change,
        )
        style_slider(self.opacity_slider)
        self.opacity_slider.set(100)
        self.opacity_slider.grid(row=9, column=0, padx=16, pady=(0, 12), sticky="ew")

    def set_internal_signatures(self, signatures: dict[str, Path]) -> None:
        """Perbarui pilihan TTD internal."""
        values = list(signatures) or ["Tidak ada TTD internal"]
        self.internal_menu.configure(values=values)
        self.internal_menu.set(values[0])

    def sync_signature_controls(
        self,
        *,
        width: float,
        rotation: int,
        opacity: float,
    ) -> None:
        """Sinkronkan ukuran, rotasi, dan opacity dari item aktif."""
        self.width_slider.set(max(40, min(500, width)))
        self.rotation_menu.set(f"{rotation}°")
        self.opacity_slider.set(int(opacity * 100))
