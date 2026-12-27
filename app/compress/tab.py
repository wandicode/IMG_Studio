# File: app/compress/tab.py
from __future__ import annotations

import customtkinter as ctk

from app.compress.ops import CompressBounds
from app.compress.tab_parts import (
    CompressTabControllerMixin,
    CompressTabLayoutMixin,
    CompressTabSliderViewMixin,
)


class CompressTab(
    CompressTabLayoutMixin,
    CompressTabSliderViewMixin,
    CompressTabControllerMixin,
    ctk.CTkFrame,
):
    """Tab Kompres terarah: pilih jenis -> upload -> inspeksi batas -> geser -> simpan."""

    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master, fg_color="transparent")
        self.bounds: CompressBounds | None = None
        self._busy: bool = False
        self._right_wrap_after_id: str | None = None
        self._tick_redraw_after_id: str | None = None
        self._build_layout()
        self._sync_category_options(self.category_menu.get())

    def destroy(self) -> None:
        # Batalkan jadwal after() yang tertunda agar tidak memicu callback setelah widget hancur.
        for job_id in (self._right_wrap_after_id, self._tick_redraw_after_id):
            if job_id is not None:
                try:
                    self.after_cancel(job_id)
                except Exception:
                    pass
        self._right_wrap_after_id = None
        self._tick_redraw_after_id = None
        super().destroy()