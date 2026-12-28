from __future__ import annotations
"""Toolbar navigasi, zoom, undo, hapus, dan simpan Edit PDF."""

from collections.abc import Callable

import customtkinter as ctk
from app.ui.theme_orange import SHELL_BG, HAIRLINE_BORDER

from app.ui.theme_orange import (
    style_folder_button,
    style_secondary_button,
    style_slider,
)


class ToolbarPanel(ctk.CTkFrame):
    """Toolbar navigasi, zoom, undo, hapus, dan simpan PDF."""

    def __init__(
        self,
        master,
        *,
        on_previous: Callable[[], None],
        on_next: Callable[[], None],
        on_zoom_drag: Callable[[float], None],
        on_zoom_commit: Callable[[float], None],
        on_undo: Callable[[], None],
        on_redo: Callable[[], None],
        on_delete: Callable[[], None],
        on_save: Callable[[], None],
    ) -> None:
        super().__init__(
            master,
            fg_color=SHELL_BG,
            border_width=1,
            border_color=HAIRLINE_BORDER,
            corner_radius=10,
        )
        self._on_zoom_commit = on_zoom_commit
        self._zoom_commit_id: str | None = None
        for column in range(9):
            self.grid_columnconfigure(column, weight=0)
        self.grid_columnconfigure(4, weight=1)

        prev_btn = ctk.CTkButton(self, text="‹", width=34, command=on_previous)
        style_secondary_button(prev_btn)
        prev_btn.grid(row=0, column=0, padx=(0, 4))

        self.page_label = ctk.CTkLabel(self, text="0 / 0", width=75)
        self.page_label.grid(row=0, column=1, padx=4)

        next_btn = ctk.CTkButton(self, text="›", width=34, command=on_next)
        style_secondary_button(next_btn)
        next_btn.grid(row=0, column=2, padx=(4, 10))

        ctk.CTkLabel(self, text="Zoom").grid(row=0, column=3, padx=(8, 4))
        self.zoom_slider = ctk.CTkSlider(
            self,
            width=150,
            from_=50,
            to=200,
            number_of_steps=15,
            command=lambda value: self._zoom_changed(value, on_zoom_drag),
        )
        style_slider(self.zoom_slider)
        self.zoom_slider.set(100)
        self.zoom_slider.grid(row=0, column=4, padx=(0, 10))

        undo_btn = ctk.CTkButton(self, text="Undo", width=72, command=on_undo)
        style_secondary_button(undo_btn)
        undo_btn.grid(row=1, column=0, padx=4, pady=(4, 4))

        redo_btn = ctk.CTkButton(self, text="Redo", width=72, command=on_redo)
        style_secondary_button(redo_btn)
        redo_btn.grid(row=1, column=1, padx=4, pady=(4, 4))

        remove_btn = ctk.CTkButton(self, text="Hapus", width=72, command=on_delete)
        style_secondary_button(remove_btn)
        remove_btn.grid(row=1, column=2, padx=4, pady=(4, 4))

        save_btn = ctk.CTkButton(self, text="Simpan PDF", width=140, command=on_save)
        style_folder_button(save_btn)
        save_btn.grid(row=1, column=3, columnspan=6, sticky="e", padx=(10, 0), pady=(4, 4))

    def _zoom_changed(
        self,
        value: float,
        on_zoom_drag: Callable[[float], None],
    ) -> None:
        """Render cepat saat drag dan jadwalkan render tajam setelah jeda."""
        """Render cepat saat digeser, lalu commit tajam setelah jeda."""
        on_zoom_drag(value)
        if self._zoom_commit_id is not None:
            self.after_cancel(self._zoom_commit_id)
        zoom = max(0.5, min(2.0, float(value) / 100.0))
        self._zoom_commit_id = self.after(
            140,
            lambda: self._commit_zoom(zoom),
        )

    def _commit_zoom(self, zoom: float) -> None:
        self._zoom_commit_id = None
        self._on_zoom_commit(zoom)

    def set_page_label(self, current: int, total: int) -> None:
        """Perbarui label halaman dengan format yang mudah dibaca."""
        self.page_label.configure(text=f"{current + 1} / {total}")

    def destroy(self) -> None:
        if self._zoom_commit_id is not None:
            try:
                self.after_cancel(self._zoom_commit_id)
            except Exception:
                pass
            self._zoom_commit_id = None
        super().destroy()
