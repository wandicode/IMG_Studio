"""Warm Studio Slate - palet visual utama IMG_Studio."""
from __future__ import annotations

import customtkinter as ctk

WINDOW_BG = "#121215"
SHELL_BG = "#18181C"
CARD_BG = "#1E1E24"
INPUT_BG = "#26262E"
HAIRLINE_BORDER = "#34343E"
ACCENT_ORANGE = "#EA580C"
ACCENT_ORANGE_HOVER = "#F97316"
ACCENT_ORANGE_PRESSED = "#C2410C"
ACCENT_ORANGE_BORDER = "#F97316"
ACCENT_ORANGE_TEXT = "#FFF7ED"
ACCENT_ORANGE_TEXT_MUTED = "#FDBA74"
ACCENT_ORANGE_TEXT_DISABLED = "#8C7A6A"
ACCENT_ORANGE_SURFACE = INPUT_BG
ACCENT_ORANGE_SURFACE_HOVER = "#332A23"
SUCCESS_COLOR = "#22C55E"
WARNING_COLOR = "#F59E0B"
ERROR_COLOR = "#EF4444"
INFO_COLOR = "#60A5FA"
TEXT_PRIMARY = "#F7F7F8"
TEXT_SECONDARY = "#A1A1AA"


def style_primary_button(btn: ctk.CTkButton) -> None:
    """Terapkan aksen burnt orange pada tombol aksi utama."""
    btn.configure(
        fg_color=ACCENT_ORANGE,
        hover_color=ACCENT_ORANGE_HOVER,
        text_color=ACCENT_ORANGE_TEXT,
        border_width=0,
        corner_radius=8,
    )


def style_secondary_button(btn: ctk.CTkButton) -> None:
    """Terapkan tombol sekunder beroutline burnt orange."""
    btn.configure(
        fg_color="transparent",
        border_width=1,
        border_color=ACCENT_ORANGE_BORDER,
        text_color=ACCENT_ORANGE_TEXT_MUTED,
        hover_color=ACCENT_ORANGE_SURFACE_HOVER,
        corner_radius=8,
    )


def style_folder_button(btn: ctk.CTkButton) -> None:
    """Terapkan gaya tombol folder dengan kontras muted."""
    btn.configure(
        fg_color=ACCENT_ORANGE_SURFACE,
        hover_color=ACCENT_ORANGE_HOVER,
        border_width=1,
        border_color=ACCENT_ORANGE_BORDER,
        text_color=ACCENT_ORANGE_TEXT_MUTED,
        text_color_disabled=ACCENT_ORANGE_TEXT_DISABLED,
        corner_radius=8,
    )


def style_segmented(seg: ctk.CTkSegmentedButton) -> None:
    """Samakan warna selected dan hover segmented button."""
    seg.configure(
        selected_color=ACCENT_ORANGE,
        selected_hover_color=ACCENT_ORANGE_HOVER,
        unselected_hover_color=ACCENT_ORANGE_SURFACE_HOVER,
        text_color=ACCENT_ORANGE_TEXT,
        fg_color=INPUT_BG,
        border_width=1,
        corner_radius=8,
    )


def style_option_menu(menu: ctk.CTkOptionMenu) -> None:
    """Samakan dropdown dengan palet burnt orange."""
    menu.configure(
        fg_color=ACCENT_ORANGE_SURFACE,
        button_color=ACCENT_ORANGE,
        button_hover_color=ACCENT_ORANGE_HOVER,
        dropdown_fg_color=INPUT_BG,
        dropdown_hover_color=ACCENT_ORANGE_PRESSED,
        text_color=ACCENT_ORANGE_TEXT,
        corner_radius=8,
    )


def style_checkbox(chk: ctk.CTkCheckBox) -> None:
    """Samakan checkbox dengan palet burnt orange."""
    chk.configure(
        fg_color=ACCENT_ORANGE,
        hover_color=ACCENT_ORANGE_HOVER,
        border_color=ACCENT_ORANGE_BORDER,
        checkmark_color=ACCENT_ORANGE_TEXT,
    )


def style_slider(slider: ctk.CTkSlider) -> None:
    """Samakan progress dan thumb slider dengan aksen utama."""
    slider.configure(
        progress_color=ACCENT_ORANGE,
        button_color=ACCENT_ORANGE_BORDER,
        button_hover_color=ACCENT_ORANGE_HOVER,
    )


def style_switch(switch: ctk.CTkSwitch) -> None:
    """Samakan switch aktif dengan aksen utama."""
    switch.configure(
        progress_color=ACCENT_ORANGE,
        button_hover_color=ACCENT_ORANGE_HOVER,
    )


def style_card(frame: ctk.CTkFrame) -> None:
    """Terapkan permukaan card Warm Studio Slate."""
    frame.configure(
        fg_color=CARD_BG,
        border_width=1,
        border_color=HAIRLINE_BORDER,
        corner_radius=12,
    )


def style_shell(frame: ctk.CTkFrame) -> None:
    """Terapkan permukaan shell/header."""
    frame.configure(
        fg_color=SHELL_BG,
        border_width=1,
        border_color=HAIRLINE_BORDER,
        corner_radius=10,
    )


def style_widget_tree(root: ctk.CTkBaseClass) -> None:
    """Rekursif menerapkan palet burnt orange ke kontrol turunan."""
    for child in root.winfo_children():
        if isinstance(child, ctk.CTkButton):
            border_w = child.cget("border_width")
            style_folder_button(child) if border_w and float(border_w) > 0 else style_primary_button(child)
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
