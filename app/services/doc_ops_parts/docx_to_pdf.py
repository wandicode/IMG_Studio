# File: app/services/doc_ops_parts/docx_to_pdf.py
from __future__ import annotations
"""Konversi DOCX dengan laporan engine dan urutan fallback aman."""

import subprocess
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path

from app.services.docx_fallback import docx_to_pdf_fallback_python
from .common import PAGE_SIZES_PT, find_libreoffice, find_wps_office


logger = logging.getLogger(__name__)

RPC_SERVER_UNAVAILABLE_HRESULT = -2147023170


def _convert_with_word_com(src: Path, expected_pdf: Path) -> None:
    """Konversi DOCX dengan Word COM; aman dipanggil dari worker thread."""
    try:
        import pythoncom
        import pywintypes
        import win32com.client
    except ImportError as exc:
        raise RuntimeError(f"Microsoft Word COM tidak tersedia: {exc}") from exc

    initialized = False
    word = None
    document = None
    try:
        pythoncom.CoInitialize()
        initialized = True
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0

        document = word.Documents.Open(
            str(src),
            False,
            True,
        )
        document.ExportAsFixedFormat(
            str(expected_pdf),
            17,
        )
        document.Close(False)
        document = None
    finally:
        if document is not None:
            try:
                document.Close(False)
            except Exception as exc:
                logger.debug("Gagal menutup dokumen Word COM: %s", exc)
        if word is not None:
            try:
                word.Quit(False, False, False)
            except Exception as exc:
                logger.debug("Gagal quit Word COM: %s", exc)
            finally:
                word = None
        if initialized:
            try:
                pythoncom.CoUninitialize()
            except Exception as exc:
                logger.debug("Gagal CoUninitialize Word COM: %s", exc)


def _is_rpc_error(exc: Exception) -> bool:
    hresult = getattr(exc, "hresult", None)
    if hresult == RPC_SERVER_UNAVAILABLE_HRESULT:
        return True
    args = getattr(exc, "args", ())
    return any(str(arg).find(str(RPC_SERVER_UNAVAILABLE_HRESULT)) >= 0 for arg in args)


def _convert_with_word_com_retry(src: Path, expected_pdf: Path) -> None:
    """Coba Word COM dua kali bila RPC server unavailable."""
    try:
        _convert_with_word_com(src, expected_pdf)
    except Exception as exc:
        if not _is_rpc_error(exc):
            raise
        time.sleep(0.35)
        logger.warning("DOCX->PDF: Word COM RPC unavailable, mencoba sekali lagi")
        _convert_with_word_com(src, expected_pdf)


def _convert_with_wps_com(src: Path, expected_pdf: Path) -> None:
    """Konversi opsional lewat COM WPS Writer bila terdeteksi."""
    try:
        import pythoncom
        import win32com.client
    except ImportError as exc:
        raise RuntimeError(f"WPS COM tidak tersedia: {exc}") from exc

    initialized = False
    wps = None
    document = None
    try:
        pythoncom.CoInitialize()
        initialized = True
        for progid in ("KWPS.Application", "WPS.Application"):
            try:
                wps = win32com.client.DispatchEx(progid)
                break
            except Exception as exc:
                logger.debug("WPS COM ProgID %s tidak tersedia: %s", progid, exc)
                wps = None
        if wps is None:
            raise RuntimeError("WPS Writer COM tidak terdeteksi")

        wps.Visible = False
        try:
            wps.DisplayAlerts = 0
        except Exception as exc:
            logger.debug("WPS COM tidak mendukung DisplayAlerts: %s", exc)
        document = wps.Documents.Open(str(src), False, True)
        document.ExportAsFixedFormat(str(expected_pdf), 17)
        document.Close(False)
        document = None
    finally:
        if document is not None:
            try:
                document.Close(False)
            except Exception as exc:
                logger.debug("Gagal menutup dokumen WPS COM: %s", exc)
        if wps is not None:
            try:
                wps.Quit()
            except Exception as exc:
                logger.debug("Gagal quit WPS COM: %s", exc)
        if initialized:
            try:
                pythoncom.CoUninitialize()
            except Exception as exc:
                logger.debug("Gagal CoUninitialize WPS COM: %s", exc)


@dataclass(slots=True)
class DocxConversionResult:
    """Hasil konversi beserta engine dan alasan kegagalan engine sebelumnya."""

    output_path: Path
    engine: str
    attempts: list[str] = field(default_factory=list)

    @property
    def summary(self) -> str:
        detail = " | ".join(self.attempts) if self.attempts else ""
        return f"{self.engine} berhasil" + (f" ({detail})" if detail else "")


def docx_to_pdf_with_result(
    docx_path: str | Path,
    output_dir: str | Path | None = None,
    page_size: str = "A4",
    margin_pt: float = 51.0,
) -> DocxConversionResult:
    """Konversi DOCX dengan prioritas akurasi; detail percobaan disimpan untuk
    log, sementara card UI hanya menampilkan status proses yang dapat dipahami."""
    src = Path(docx_path)
    if not src.exists():
        raise FileNotFoundError(f"File Word tidak ditemukan: {src}")
    if src.suffix.lower() != ".docx":
        raise ValueError("Hanya file .docx yang didukung untuk konversi ke PDF.")

    dest_dir = Path(output_dir) if output_dir else src.parent
    dest_dir.mkdir(parents=True, exist_ok=True)
    expected_pdf = dest_dir / f"{src.stem}.pdf"
    attempts: list[str] = []

    if expected_pdf.exists():
        expected_pdf.unlink(missing_ok=True)

    soffice = find_libreoffice()
    if soffice:
        cmd = [
            soffice,
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(dest_dir),
            str(src),
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if result.returncode == 0 and expected_pdf.exists():
                attempts.append("LibreOffice berhasil")
                logger.info("DOCX->PDF: LibreOffice berhasil: %s", expected_pdf)
                return DocxConversionResult(expected_pdf, "LibreOffice", attempts)
            stderr = (result.stderr or "").strip()
            stdout = (result.stdout or "").strip()
            reason = stderr or stdout or f"kode keluar {result.returncode}"
            attempts.append(f"LibreOffice gagal: {reason}")
            logger.warning("DOCX->PDF: LibreOffice gagal untuk %s: %s", src, reason)
        except (OSError, subprocess.SubprocessError) as exc:
            attempts.append(f"LibreOffice gagal dijalankan: {exc}")
            logger.warning("DOCX->PDF: LibreOffice gagal dijalankan: %s", exc)
    else:
        reason = "Binary soffice.exe/libreoffice tidak ditemukan"
        attempts.append(reason)
        logger.warning("DOCX->PDF: %s", reason)

    try:
        _convert_with_word_com_retry(src, expected_pdf)
        if expected_pdf.exists():
            attempts.append("Word COM berhasil")
            logger.info("DOCX->PDF: Word COM berhasil: %s", expected_pdf)
            return DocxConversionResult(expected_pdf, "Word COM", attempts)
        reason = "Word COM selesai tetapi PDF tidak ditemukan"
        attempts.append(f"Word COM gagal: {reason}")
        logger.warning("DOCX->PDF: %s", reason)
    except Exception as exc:
        reason = f"{type(exc).__name__}: {exc}"
        attempts.append(f"Word COM gagal: {reason}")
        logger.warning("DOCX->PDF: Word COM gagal untuk %s: %s", src, reason)

    wps_available = find_wps_office()
    if wps_available:
        try:
            _convert_with_wps_com(src, expected_pdf)
            if expected_pdf.exists():
                attempts.append("WPS Office COM berhasil")
                logger.info("DOCX->PDF: WPS Office COM berhasil: %s", expected_pdf)
                return DocxConversionResult(expected_pdf, "WPS Office COM", attempts)
            reason = "WPS COM selesai tetapi PDF tidak ditemukan"
            attempts.append(f"WPS Office COM gagal: {reason}")
            logger.warning("DOCX->PDF: %s", reason)
        except Exception as exc:
            reason = f"{type(exc).__name__}: {exc}"
            attempts.append(f"WPS Office COM gagal: {reason}")
            logger.warning("DOCX->PDF: WPS Office COM gagal untuk %s: %s", src, reason)
    else:
        attempts.append("WPS Office tidak ditemukan")

    page_key = page_size.upper()
    size_pt = PAGE_SIZES_PT.get(page_key, PAGE_SIZES_PT["A4"])
    try:
        output = docx_to_pdf_fallback_python(
            src,
            expected_pdf,
            page_size_pt=size_pt,
            margin_pt=margin_pt,
        )
        if not output.exists():
            raise RuntimeError("Fallback Python selesai tetapi PDF tidak ditemukan.")
        attempts.append("Fallback Python berhasil")
        logger.info("DOCX->PDF: fallback Python berhasil: %s", output)
        return DocxConversionResult(output, "fallback Python", attempts)
    except Exception as exc:
        reason = f"{type(exc).__name__}: {exc}"
        attempts.append(f"Fallback Python gagal: {reason}")
        logger.exception("DOCX->PDF: fallback Python gagal untuk %s", src)
        raise RuntimeError(
            "Semua engine DOCX -> PDF gagal.\n"
            + "\n".join(attempts)
        ) from exc


def docx_to_pdf(
    docx_path: str | Path,
    output_dir: str | Path | None = None,
    page_size: str = "A4",
    margin_pt: float = 51.0,
) -> Path:
    """Konversi file Word (.docx) ke PDF: LibreOffice -> docx2pdf -> fallback Python internal."""
    return docx_to_pdf_with_result(
        docx_path,
        output_dir,
        page_size,
        margin_pt,
    ).output_path