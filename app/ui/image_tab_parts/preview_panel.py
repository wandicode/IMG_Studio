# File: app/ui/image_tab_parts/preview_panel.py
from __future__ import annotations
"""Panel preview gambar dengan checkerboard dan referensi CTkImage."""

from collections.abc import Callable
import customtkinter as ctk
from PIL import Image

from app.services.image_ops import make_checkerboard_preview
from app.ui.theme_orange import (
    CARD_BG,
    SHELL_BG,
    HAIRLINE_BORDER,
    style_checkbox,
)


class PreviewPanel(ctk.CTkFrame):
    """Panel preview kanan memakai CTkImage agar aman di scaling HighDPI Windows."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        on_toggle_checker: Callable[[], None],
        on_save: Callable[[], None] | None = None,
        max_size: tuple[int, int] = (720, 480),
    ) -> None:
        super().__init__(
            master,
            corner_radius=12,
            fg_color=CARD_BG,
            border_width=1,
            border_color=HAIRLINE_BORDER,
        )
        self._on_toggle_checker = on_toggle_checker
        self._on_save = on_save
        self._max_size = max_size
        # Simpan referensi CTkImage agar tidak ter-garbage-collect dan bebas warning HighDPI.
        self._preview_ctk_img: ctk.CTkImage | None = None
        self._last_img: Image.Image | None = None

        self._build()

    def _build(self) -> None:
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 6))

        ctk.CTkLabel(
            header,
            text="Preview (Checkerboard = Transparan)",
            font=ctk.CTkFont(size=15, weight="bold"),
        ).pack(side="left")

        self.meta_label = ctk.CTkLabel(header, text="", text_color="gray75")
        self.meta_label.pack(side="right")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right", padx=(8, 0))
        from app.ui.theme_orange import style_secondary_button, style_primary_button
        zoom_btn = ctk.CTkButton(
            actions,
            text="Zoom Fit",
            width=90,
            command=lambda: self.render(self._last_img) if self._last_img is not None else None,
        )
        style_secondary_button(zoom_btn)
        zoom_btn.pack(side="left", padx=(0, 6))
        if self._on_save is not None:
            save_btn = ctk.CTkButton(
                actions,
                text="Unduh / Simpan",
                width=130,
                command=self._on_save,
            )
            style_primary_button(save_btn)
            save_btn.pack(side="left")

        self.preview_canvas = ctk.CTkLabel(
            self,
            text="Seret atau pilih gambar\nDropzone preview",
            text_color="gray70",
            fg_color=SHELL_BG,
            corner_radius=10,
            border_width=1,
            border_color="#34343E",
        )
        self.preview_canvas.grid(row=1, column=0, sticky="nsew", padx=16, pady=8)

        self.checker_var = ctk.BooleanVar(value=True)
        checker_chk = ctk.CTkCheckBox(
            self,
            text="Tampilkan latar checkerboard",
            variable=self.checker_var,
            command=self._handle_toggle,
        )
        # Samakan warna checkbox checkerboard dengan palet burnt orange di panel kontrol.
        style_checkbox(checker_chk)
        checker_chk.grid(row=2, column=0, sticky="w", padx=16, pady=(4, 12))

    def _handle_toggle(self) -> None:
        # Render ulang dari gambar terakhir tanpa menjalankan ulang pipeline TTD.
        if self._last_img is not None:
            self.render(self._last_img)
        self._on_toggle_checker()

    def set_meta(self, text: str) -> None:
        self.meta_label.configure(text=text)

    def render(self, img: Image.Image) -> None:
        self._last_img = img
        if self.checker_var.get():
            preview_pil = make_checkerboard_preview(img, max_size=self._max_size)
        else:
            preview_pil = img.convert("RGBA").copy()
            preview_pil.thumbnail(self._max_size, Image.Resampling.LANCZOS)

        w, h = preview_pil.size
        self._preview_ctk_img = ctk.CTkImage(
            light_image=preview_pil,
            dark_image=preview_pil,
            size=(w, h),
        )
        self.preview_canvas.configure(image=self._preview_ctk_img, text="")