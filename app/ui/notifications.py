from __future__ import annotations
"""Notifikasi internal toast dan dialog modal bertema aplikasi."""

from typing import Literal

import customtkinter as ctk

from app.ui.theme_orange import (
    ACCENT_ORANGE,
    ACCENT_ORANGE_BORDER,
    ACCENT_ORANGE_HOVER,
    ACCENT_ORANGE_TEXT,
    CARD_BG,
    INPUT_BG,
    HAIRLINE_BORDER,
    SUCCESS_COLOR,
    WARNING_COLOR,
    ERROR_COLOR,
    INFO_COLOR,
    TEXT_SECONDARY,
    WINDOW_BG,
    SHELL_BG,
)


NotificationLevel = Literal["info", "success", "warning", "error"]

_toast_frames: list[ctk.CTkFrame] = []
_toast_root = None


def _sanitize_ui_text(text: str) -> str:
    """Saring detail teknis sebelum tampil ke UI; pengecualian tetap dicatat lewat log atau exception backend."""
    cleaned = " ".join(str(text or "").replace("\r", "\n").split())
    lowered = cleaned.lower()
    technical_markers = (
        "traceback",
        "hresult",
        "rpc",
        "win32",
        "pythoncom",
        "raster ",
        "struktur ",
        "fallback ",
        "engine:",
        "probe",
    )
    if any(marker in lowered for marker in technical_markers):
        return "Proses belum dapat diselesaikan. Silakan coba lagi."
    if len(cleaned) > 600:
        cleaned = cleaned[:597].rstrip() + "..."
    return cleaned


def _resolve_root(master=None):
    """Temukan jendela aplikasi teratas atau kembalikan None bila belum dimuat."""
    try:
        if master is not None:
            return master.winfo_toplevel()
        for widget in ctk.CTk._all_children:
            try:
                if widget.winfo_exists():
                    return widget
            except Exception:
                continue
    except Exception:
        pass
    return None


def _reposition_toasts(root) -> None:
    # Toast bertumpuk dari bawah; berpindah root atau menutup frame lama
    # harus langsung menggeser sisa notifikasi agar tidak menutupi kartu.
    global _toast_frames
    active = []
    for frame in list(_toast_frames):
        try:
            if frame.winfo_exists() and frame.winfo_toplevel() is root:
                active.append(frame)
        except Exception:
            pass
    _toast_frames = active
    bottom = 16
    for frame in reversed(active):
        frame.place(
            relx=1.0,
            rely=1.0,
            x=-16,
            y=-bottom,
            anchor="se",
        )
        bottom += max(58, frame.winfo_reqheight()) + 8


def show_toast(
    title: str,
    message: str = "",
    level: NotificationLevel = "info",
    master=None,
    duration_ms: int = 4200,
) -> None:
    """Tampilkan notifikasi internal non-blocking yang auto-dismiss."""
    root = _resolve_root(master)
    if root is None:
        return

    palette = {
        "info": (INFO_COLOR, INFO_COLOR),
        "success": (SUCCESS_COLOR, SUCCESS_COLOR),
        "warning": (ACCENT_ORANGE, ACCENT_ORANGE_TEXT),
        "error": (ERROR_COLOR, "#FCA5A5"),
    }
    background, accent = palette[level]

    message = _sanitize_ui_text(message)
    title = _sanitize_ui_text(title)
    frame = ctk.CTkFrame(
        root,
        width=360,
        corner_radius=10,
        fg_color=CARD_BG,
        border_width=1,
        border_color=accent,
    )
    frame.grid_columnconfigure(0, weight=1)

    title_label = ctk.CTkLabel(
        frame,
        text=title,
        text_color=accent,
        font=ctk.CTkFont(size=14, weight="bold"),
        anchor="w",
    )
    title_label.grid(row=0, column=0, padx=(12, 6), pady=(10, 2), sticky="w")

    close = ctk.CTkButton(
        frame,
        text="×",
        width=28,
        height=28,
        fg_color="transparent",
        hover_color=ACCENT_ORANGE_HOVER,
        text_color=ACCENT_ORANGE_TEXT,
        command=lambda: _dismiss_toast(frame, root),
    )
    close.grid(row=0, column=1, padx=(0, 8), pady=(8, 2), sticky="e")

    if message:
        ctk.CTkLabel(
            frame,
            text=message,
            text_color=TEXT_SECONDARY,
            justify="left",
            wraplength=330,
            anchor="w",
        ).grid(row=1, column=0, columnspan=2, padx=12, pady=(0, 10), sticky="w")

    _toast_frames.append(frame)
    _reposition_toasts(root)

    if duration_ms > 0:
        frame.after(duration_ms, lambda: _dismiss_toast(frame, root))

    try:
        root.bind("<Configure>", lambda event: _reposition_toasts(root), add="+")
    except Exception:
        pass


def _dismiss_toast(frame: ctk.CTkFrame, root) -> None:
    try:
        frame.destroy()
    except Exception:
        pass
    _reposition_toasts(root)


def show_info(title: str, message: str = "", master=None) -> None:
    show_toast(title, message, "info", master)


def show_success(title: str, message: str = "", master=None) -> None:
    show_toast(title, message, "success", master)


def show_warning(title: str, message: str = "", master=None) -> None:
    show_toast(title, message, "warning", master)


def show_error(title: str, message: str = "", master=None) -> None:
    """Tampilkan error penting secara modal; pesan mentah tetap menjadi tanggung jawab caller untuk logging."""
    title = _sanitize_ui_text(title)
    message = _sanitize_ui_text(message)
    root = _resolve_root(master)
    if root is None:
        return
    dialog = ctk.CTkToplevel(root)
    dialog.title(title)
    dialog.geometry("420x210")
    dialog.minsize(360, 190)
    dialog.resizable(False, False)
    dialog.configure(fg_color=WINDOW_BG)
    dialog.transient(root)

    try:
        dialog.grab_set()
    except Exception:
        pass

    frame = ctk.CTkFrame(
        dialog,
        fg_color=CARD_BG,
        corner_radius=12,
        border_width=1,
        border_color=ERROR_COLOR,
    )
    frame.pack(fill="both", expand=True, padx=12, pady=12)

    ctk.CTkLabel(
        frame,
        text=title,
        text_color="#FCA5A5",
        font=ctk.CTkFont(size=16, weight="bold"),
        anchor="w",
    ).pack(fill="x", padx=16, pady=(14, 8))
    ctk.CTkLabel(
        frame,
        text=message,
        wraplength=360,
        justify="left",
        text_color=ACCENT_ORANGE_TEXT,
        anchor="w",
    ).pack(fill="x", padx=16, pady=(0, 12))

    button = ctk.CTkButton(
        frame,
        text="Tutup",
        width=100,
        fg_color=ACCENT_ORANGE,
        hover_color=ACCENT_ORANGE_HOVER,
        text_color=ACCENT_ORANGE_TEXT,
        border_width=1,
        border_color=ACCENT_ORANGE_BORDER,
        command=dialog.destroy,
    )
    button.pack(pady=(4, 14), padx=16)

    dialog.after(10, lambda: dialog.focus_force())
    try:
        dialog.wait_window()
    except Exception:
        pass


def ask_confirm(
    title: str,
    message: str,
    master=None,
) -> bool:
    """Tanyakan konfirmasi melalui dialog CTkToplevel modal."""
    title = _sanitize_ui_text(title)
    message = _sanitize_ui_text(message)
    root = _resolve_root(master)
    if root is None:
        return False

    result = False
    dialog = ctk.CTkToplevel(root)
    dialog.title(title)
    dialog.geometry("420x190")
    dialog.minsize(360, 170)
    dialog.resizable(False, False)
    dialog.configure(fg_color=WINDOW_BG)
    dialog.transient(root)
    try:
        dialog.grab_set()
    except Exception:
        pass

    frame = ctk.CTkFrame(
        dialog,
        fg_color=CARD_BG,
        corner_radius=12,
        border_width=1,
        border_color=ACCENT_ORANGE_BORDER,
    )
    frame.pack(fill="both", expand=True, padx=12, pady=12)
    ctk.CTkLabel(
        frame,
        text=title,
        text_color=ACCENT_ORANGE_TEXT,
        font=ctk.CTkFont(size=16, weight="bold"),
        anchor="w",
    ).pack(fill="x", padx=16, pady=(14, 8))
    ctk.CTkLabel(
        frame,
        text=message,
        wraplength=360,
        justify="left",
        anchor="w",
    ).pack(fill="x", padx=16, pady=(0, 12))

    def confirm() -> None:
        nonlocal result
        result = True
        dialog.destroy()

    buttons = ctk.CTkFrame(frame, fg_color="transparent")
    buttons.pack(pady=(4, 14))
    ctk.CTkButton(
        buttons,
        text="Batal",
        width=100,
        fg_color="transparent",
        border_width=1,
        border_color=ACCENT_ORANGE_BORDER,
        text_color=ACCENT_ORANGE_TEXT,
        hover_color=ACCENT_ORANGE_HOVER,
        command=dialog.destroy,
    ).grid(row=0, column=0, padx=6)
    ctk.CTkButton(
        buttons,
        text="Ya",
        width=100,
        fg_color=ACCENT_ORANGE,
        hover_color=ACCENT_ORANGE_HOVER,
        text_color=ACCENT_ORANGE_TEXT,
        border_width=1,
        border_color=ACCENT_ORANGE_BORDER,
        command=confirm,
    ).grid(row=0, column=1, padx=6)

    dialog.after(10, lambda: dialog.focus_force())
    try:
        dialog.wait_window()
    except Exception:
        pass
    return result
