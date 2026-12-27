# File: app/ui/theme_orange.py
from __future__ import annotations

import customtkinter as ctk

# Palet burnt orange / rust yang kalem untuk dark mode agar tombol lebar tidak menyilaukan.
ACCENT_ORANGE = "#9A3412"
ACCENT_ORANGE_HOVER = "#7C2D12"
ACCENT_ORANGE_PRESSED = "#63220D"
ACCENT_ORANGE_BORDER = "#B45309"
ACCENT_ORANGE_TEXT = "#F5E6DC"
ACCENT_ORANGE_TEXT_MUTED = "#E7C2A8"
ACCENT_ORANGE_TEXT_DISABLED = "#7D6252"
ACCENT_ORANGE_SURFACE = "#2B1810"
ACCENT_ORANGE_SURFACE_HOVER = "#3A2015"


def style_primary_button(btn: ctk.CTkButton) -> None:
    """Terapkan warna burnt orange kalem pada tombol aksi utama."""
    btn.configure(
        fg_color=ACCENT_ORANGE,
        hover_color=ACCENT_ORANGE_HOVER,
        text_color=ACCENT_ORANGE_TEXT,
    )


def style_secondary_button(btn: ctk.CTkButton) -> None:
    """Terapkan gaya tombol sekunder (outline muted orange) untuk aksi pendukung."""
    btn.configure(
        fg_color="transparent",
        border_width=1,
        border_color=ACCENT_ORANGE_BORDER,
        text_color=ACCENT_ORANGE_TEXT_MUTED,
        hover_color=ACCENT_ORANGE_SURFACE_HOVER,
    )


def style_folder_button(btn: ctk.CTkButton) -> None:
    """Terapkan gaya tombol Buka Folder dengan kontras halus saat aktif maupun disabled."""
    btn.configure(
        fg_color=ACCENT_ORANGE_SURFACE,
        hover_color=ACCENT_ORANGE_HOVER,
        border_width=1,
        border_color=ACCENT_ORANGE_BORDER,
        text_color=ACCENT_ORANGE_TEXT_MUTED,
        text_color_disabled=ACCENT_ORANGE_TEXT_DISABLED,
    )


def style_segmented(seg: ctk.CTkSegmentedButton) -> None:
    """Samakan warna terpilih dan hover pada CTkSegmentedButton ke burnt orange."""
    seg.configure(
        selected_color=ACCENT_ORANGE,
        selected_hover_color=ACCENT_ORANGE_HOVER,
        unselected_hover_color=ACCENT_ORANGE_SURFACE_HOVER,
        text_color=ACCENT_ORANGE_TEXT,
    )


def style_option_menu(menu: ctk.CTkOptionMenu) -> None:
    """Samakan warna dropdown OptionMenu dengan aksen burnt orange."""
    menu.configure(
        fg_color=ACCENT_ORANGE_SURFACE,
        button_color=ACCENT_ORANGE,
        button_hover_color=ACCENT_ORANGE_HOVER,
        dropdown_fg_color="#241914",
        dropdown_hover_color=ACCENT_ORANGE_PRESSED,
        text_color=ACCENT_ORANGE_TEXT,
    )


def style_checkbox(chk: ctk.CTkCheckBox) -> None:
    """Samakan warna centang dan border checkbox ke burnt orange."""
    chk.configure(
        fg_color=ACCENT_ORANGE,
        hover_color=ACCENT_ORANGE_HOVER,
        border_color=ACCENT_ORANGE_BORDER,
        checkmark_color=ACCENT_ORANGE_TEXT,
    )


def style_slider(slider: ctk.CTkSlider) -> None:
    """Samakan progress, thumb, dan hover slider ke burnt orange."""
    slider.configure(
        progress_color=ACCENT_ORANGE,
        button_color=ACCENT_ORANGE_BORDER,
        button_hover_color=ACCENT_ORANGE_HOVER,
    )


def style_switch(switch: ctk.CTkSwitch) -> None:
    """Samakan warna aktif switch ke burnt orange."""
    switch.configure(
        progress_color=ACCENT_ORANGE,
        button_hover_color=ACCENT_ORANGE_HOVER,
    )


def style_widget_tree(root: ctk.CTkBaseClass) -> None:
    """Rekursif menyamakan kontrol CustomTkinter di dalam sebuah tab/frame ke palet burnt orange."""
    for child in root.winfo_children():
        if isinstance(child, ctk.CTkButton):
            border_w = child.cget("border_width")
            if border_w and float(border_w) > 0:
                style_folder_button(child)
            else:
                style_primary_button(child)
        elif isinstance(child, ctk.CTkSegmentedButton):
            style_segmented(child)
        elif isinstance(child, ctk.CTkOptionMenu):
            style_option_menu(child)
        elif isinstance(child, ctk.CTkCheckBox):
            style_checkbox(child)
        elif isinstance(child, ctk.CTkSlider):
            style_slider(child)
        elif isinstance(child, ctk.CTkSwitch):
            style_switch(child)

        if isinstance(child, ctk.CTkBaseClass):
            style_widget_tree(child)