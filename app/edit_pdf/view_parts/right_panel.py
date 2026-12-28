from __future__ import annotations
"""Panel daftar item TTD dan pemindahan antar halaman."""

from collections.abc import Callable
from pathlib import Path

import customtkinter as ctk

from app.edit_pdf.controller import PdfEditorController
from app.ui.theme_orange import (
    CARD_BG,
    HAIRLINE_BORDER,
    style_option_menu,
    style_primary_button,
    style_secondary_button,
)


class RightItemsPanel(ctk.CTkFrame):
    """Daftar item TTD dan kontrol pindah halaman."""

    def __init__(
        self,
        master,
        controller: PdfEditorController,
        *,
        on_select_item: Callable[[str], None],
        on_move_page: Callable[[str], None],
    ) -> None:
        super().__init__(
            master,
            width=220,
            corner_radius=12,
            fg_color=CARD_BG,
            border_width=1,
            border_color=HAIRLINE_BORDER,
        )
        self.controller = controller
        self.on_select_item = on_select_item
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text="Item TTD",
            font=ctk.CTkFont(size=15, weight="bold"),
        ).grid(row=0, column=0, padx=14, pady=(14, 8), sticky="w")

        self.item_list = ctk.CTkScrollableFrame(
            self,
            height=330,
            fg_color="transparent",
        )
        self.item_list.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

        ctk.CTkLabel(self, text="Pindahkan ke halaman").grid(
            row=2, column=0, padx=14, pady=(6, 3), sticky="w"
        )
        self.move_page_menu = ctk.CTkOptionMenu(
            self,
            values=["1"],
            command=on_move_page,
        )
        style_option_menu(self.move_page_menu)
        self.move_page_menu.grid(row=3, column=0, padx=14, pady=(0, 12), sticky="ew")

    def set_page_values(self, page_count: int) -> None:
        """Siapkan nilai dropdown 1 sampai jumlah halaman."""
        """Perbarui opsi nomor halaman."""
        values = [str(index + 1) for index in range(page_count)]
        self.move_page_menu.configure(values=values or ["1"])
        self.move_page_menu.set("1")

    def set_move_page(self, page_index: int) -> None:
        """Sinkronkan dropdown dengan halaman item aktif."""
        self.move_page_menu.set(str(page_index + 1))

    def refresh_items(self) -> None:
        """Bangun ulang daftar tombol item agar seleksi tetap konsisten."""
        """Tampilkan ulang daftar item TTD."""
        for child in self.item_list.winfo_children():
            child.destroy()
        for index, item in enumerate(self.controller.state.items, start=1):
            name = Path(item.image_path).name
            label = f"{index}. Hal {item.page_index + 1} • {name}"
            button = ctk.CTkButton(
                self.item_list,
                text=label,
                height=32,
                anchor="w",
                command=lambda item_id=item.item_id: self.on_select_item(item_id),
            )
            if item.item_id == self.controller.state.active_item_id:
                style_primary_button(button)
            else:
                style_secondary_button(button)
            button.pack(fill="x", padx=4, pady=3)
