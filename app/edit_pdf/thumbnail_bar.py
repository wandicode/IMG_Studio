from __future__ import annotations
"""Strip thumbnail halaman PDF untuk navigasi cepat."""

from typing import Callable

import customtkinter as ctk
from PIL import Image
from app.ui.theme_orange import ACCENT_ORANGE, ACCENT_ORANGE_HOVER, ACCENT_ORANGE_SURFACE_HOVER


class ThumbnailStripView(ctk.CTkScrollableFrame):
    """Strip thumbnail lazy untuk seluruh halaman PDF."""

    def __init__(
        self,
        master,
        on_page_selected: Callable[[int], None],
    ) -> None:
        super().__init__(master, height=170, orientation="horizontal", fg_color="transparent")
        self.on_page_selected = on_page_selected
        self._ctk_image_refs: dict[int, ctk.CTkImage] = {}
        self._buttons: dict[int, ctk.CTkButton] = {}

    def clear(self) -> None:
        for child in self.winfo_children():
            child.destroy()
        self._ctk_image_refs.clear()
        self._buttons.clear()

    def add_page(
        self,
        page_index: int,
        image: Image.Image,
        selected: bool = False,
    ) -> None:
        """Tambahkan satu thumbnail dan callback lompat halaman."""
        ctk_image = ctk.CTkImage(
            light_image=image,
            dark_image=image,
            size=(image.width, image.height),
        )
        self._ctk_image_refs[page_index] = ctk_image
        button = ctk.CTkButton(
            self,
            text=f"Hal {page_index + 1}",
            image=ctk_image,
            compound="top",
            width=145,
            height=145,
            command=lambda index=page_index: self.on_page_selected(index),
        )
        if selected:
            button.configure(fg_color=ACCENT_ORANGE, hover_color=ACCENT_ORANGE_HOVER)
        button.grid(row=0, column=page_index, padx=6, pady=6)
        self._buttons[page_index] = button

    def set_selected(self, page_index: int) -> None:
        for index, button in self._buttons.items():
            if index == page_index:
                button.configure(fg_color=ACCENT_ORANGE, hover_color=ACCENT_ORANGE_HOVER)
            else:
                button.configure(fg_color="transparent", hover_color=ACCENT_ORANGE_SURFACE_HOVER)
