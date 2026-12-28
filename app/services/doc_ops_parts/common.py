# File: app/services/doc_ops_parts/common.py
from __future__ import annotations
"""Konstanta halaman dan deteksi instalasi Office pada Windows."""

import shutil
import os
from pathlib import Path

# Ukuran halaman standar dalam satuan point PDF (1 inch = 72 pt).
PAGE_SIZES_PT: dict[str, tuple[float, float]] = {
    "A4": (595.28, 841.89),
    "LETTER": (612.0, 792.0),
    "F4": (609.45, 935.43),
}

EXCEL_EXTS = {".xlsx", ".xlsm", ".xls", ".csv"}


def find_libreoffice() -> str | None:
    """Cari binary LibreOffice / soffice di PATH atau lokasi instalasi umum Windows."""
    found = shutil.which("soffice") or shutil.which("libreoffice")
    if found:
        return found

    candidates = [
        Path(r"C:\Program Files\LibreOffice\program\soffice.exe"),
        Path(r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"),
        Path(os.path.expandvars(r"%LOCALAPPDATA%\Programs\LibreOffice\program\soffice.exe")),
    ]
    for env_name in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        root = os.environ.get(env_name)
        if not root:
            continue
        base = Path(root)
        candidates.extend(base.glob("LibreOffice*/program/soffice.exe"))
        candidates.append(base / "LibreOffice" / "program" / "soffice.exe")

    try:
        import winreg
        for hive_key in (
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\LibreOffice\UNO\InstallPath"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\LibreOffice\UNO\InstallPath"),
        ):
            try:
                with winreg.OpenKey(hive_key[0], hive_key[1]) as key:
                    install_path, _ = winreg.QueryValueEx(key, "")
                    candidates.append(Path(install_path) / "soffice.exe")
            except (OSError, FileNotFoundError):
                continue
    except (ImportError, AttributeError):
        pass

    for path in candidates:
        try:
            if path.is_file():
                return str(path)
        except OSError:
            continue
    return None


def find_wps_office() -> str | None:
    """Deteksi executable WPS Office tanpa menjalankan konversi otomatis."""
    found = shutil.which("wps") or shutil.which("wps.exe") or shutil.which("wpsoffice")
    if found:
        return found

    candidates = []
    for env_name in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        root = os.environ.get(env_name)
        if not root:
            continue
        base = Path(root)
        candidates.extend(base.glob("Kingsoft/WPS Office/**/wps.exe"))
        candidates.extend(base.glob("WPS Office/**/wps.exe"))
        candidates.extend(base.glob("Kingsoft/WPS Office/**/wpswriter.exe"))

    candidates.extend([
        Path(r"C:\Program Files\Kingsoft\WPS Office\ksolaunch.exe"),
        Path(r"C:\Program Files (x86)\Kingsoft\WPS Office\ksolaunch.exe"),
    ])
    for path in candidates:
        try:
            if path.is_file():
                return str(path)
        except OSError:
            continue
    return None