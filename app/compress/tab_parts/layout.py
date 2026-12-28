# File: app/compress/tab_parts/layout.py
from __future__ import annotations
"""Pembangun layout panel alur kompresi dan ringkasan hasil."""

import tkinter as tk
import customtkinter as ctk
from app.ui.theme_orange import CARD_BG, HAIRLINE_BORDER, SHELL_BG

from app.compress.ops import CATEGORIES


class CompressTabLayoutMixin:
    """Mixin pembangunan tata letak UI kiri (kontrol) dan kanan (info + loading)."""

    def _build_layout(self) -> None:
        """Susun panel jenis file/target dan panel ringkasan sebagai kartu terpisah."""
        # Bagi layar menjadi dua kolom simetris agar alur kontrol dan hasil mudah dipindai.
        self.grid_columnconfigure(0, weight=1, uniform="compress_cols")
        self.grid_columnconfigure(1, weight=1, uniform="compress_cols")
        self.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(
            self,
            corner_radius=12,
            fg_color=CARD_BG,
            border_width=1,
            border_color=HAIRLINE_BORDER,
        )
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=8)

        ctk.CTkLabel(
            left,
            text="Kompres File (Alur Terarah)",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(padx=16, pady=(16, 4), anchor="w")

        ctk.CTkLabel(
            left,
            text="1. Pilih jenis file → 2. Upload → 3. Geser sesuai batas file",
            text_color="gray75",
        ).pack(padx=16, pady=(0, 14), anchor="w")

        ctk.CTkLabel(left, text="1. Jenis File", font=ctk.CTkFont(weight="bold")).pack(
            padx=16, anchor="w"
        )
        self.category_menu = ctk.CTkOptionMenu(
            left,
            values=list(CATEGORIES),
            command=self._on_category_change,
        )
        self.category_menu.set("JPG / WEBP")
        self.category_menu.pack(fill="x", padx=16, pady=(4, 12))

        self.pick_btn = ctk.CTkButton(
            left,
            text="2. Pilih File Sesuai Jenis",
            command=self._on_pick_file,
        )
        self.pick_btn.pack(fill="x", padx=16, pady=(0, 8))

        self.file_label = ctk.CTkLabel(
            left,
            text="Belum ada file dipilih",
            wraplength=420,
            justify="left",
            text_color="gray75",
        )
        self.file_label.pack(padx=16, pady=(0, 12), anchor="w")

        self.notice_frame = ctk.CTkFrame(left, corner_radius=8, fg_color=("gray85", "gray20"))
        self.notice_frame.pack(fill="x", padx=16, pady=(0, 14))
        self.notice_label = ctk.CTkLabel(
            self.notice_frame,
            text="Pilih jenis file terlebih dahulu lalu upload file untuk melihat batas kompres.",
            wraplength=400,
            justify="left",
        )
        self.notice_label.pack(padx=12, pady=10, anchor="w")

        self.slider_title = ctk.CTkLabel(
            left,
            text="3. Target Ukuran (Geser sesuai batas file)",
            font=ctk.CTkFont(weight="bold"),
        )
        self.slider_title.pack(padx=16, anchor="w")

        self.target_slider = ctk.CTkSlider(
            left,
            from_=0,
            to=100,
            command=self._on_slider_change,
            state="disabled",
        )
        self.target_slider.pack(fill="x", padx=16, pady=(6, 0))

        # Garis pendek pembatas zona Aman vs Agresif di bawah slider.
        self.safe_tick_canvas = tk.Canvas(
            left,
            height=30,
            highlightthickness=0,
            bd=0,
            bg=CARD_BG,
        )
        self.safe_tick_canvas.pack(fill="x", padx=16, pady=(0, 4))
        self.safe_tick_canvas.bind("<Configure>", self._on_tick_configure)

        self.bounds_label = ctk.CTkLabel(
            left,
            text="Min: -  •  Aman ≥ -  •  Target: -  •  Max: -",
            text_color="gray75",
            wraplength=440,
            justify="left",
        )
        self.bounds_label.pack(padx=16, pady=(0, 12), anchor="w")

        # Kontrol khusus TXT di-pack secara dinamis saat kategori TXT dipilih.
        self.zip_level_label = ctk.CTkLabel(left, text="Level Kompres ZIP (TXT): 6")
        self.zip_slider = ctk.CTkSlider(
            left,
            from_=1,
            to=9,
            number_of_steps=8,
            command=self._on_zip_change,
            state="disabled",
        )
        self.zip_slider.set(6)

        self.docx_fallback_var = ctk.BooleanVar(value=False)
        self.docx_fallback_chk = ctk.CTkCheckBox(
            left,
            text="Gunakan format PDF bila target DOCX terlalu kecil",
            variable=self.docx_fallback_var,
        )

        self.compress_btn = ctk.CTkButton(
            left,
            text="Kompres & Simpan...",
            command=self._on_compress,
            state="disabled",
        )
        self.compress_btn.pack(fill="x", padx=16, pady=(0, 16))

        self.right = ctk.CTkScrollableFrame(
            self,
            corner_radius=12,
            fg_color=CARD_BG,
            border_width=1,
            border_color=HAIRLINE_BORDER,
        )
        self.right.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=8)
        self.right.bind("<Configure>", self._on_right_configure)

        ctk.CTkLabel(
            self.right,
            text="Info Batas & Hasil Kompres",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(padx=16, pady=(16, 8), anchor="w")

        self.meta_label = ctk.CTkLabel(
            self.right,
            text="Metadata: -",
            anchor="w",
            justify="left",
            wraplength=320,
            text_color="gray75",
        )
        self.meta_label.pack(fill="x", padx=16, pady=(0, 12), anchor="w")

        self.empty_result_label = ctk.CTkLabel(
            self.right,
            text="◇\nBelum ada proses kompresi\nPilih file untuk melihat ringkasan",
            text_color="gray70",
            justify="center",
        )
        self.empty_result_label.pack(padx=16, pady=(24, 16))

        # Indikator loading visual di area Info Batas & Hasil Kompres (disembunyikan saat idle).
        self.loading_frame = ctk.CTkFrame(
            self.right,
            corner_radius=8,
            fg_color=("gray85", "gray20"),
        )
        self.loading_status_label = ctk.CTkLabel(
            self.loading_frame,
            text="Sedang memproses kompresi...",
            anchor="w",
            justify="left",
            wraplength=300,
            text_color=("#FDBA74", "#FDBA74"),
        )
        self.loading_status_label.pack(fill="x", padx=12, pady=(10, 6), anchor="w")

        self.loading_bar = ctk.CTkProgressBar(self.loading_frame, mode="indeterminate")
        self.loading_bar.pack(fill="x", padx=12, pady=(0, 12))

        self.result_label = ctk.CTkLabel(
            self.right,
            text="Belum ada proses kompres.",
            anchor="w",
            justify="left",
            wraplength=320,
        )
        self.result_label.pack(fill="x", padx=16, pady=(0, 16), anchor="w")