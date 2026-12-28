from __future__ import annotations
"""State dan operasi CRUD/Undo/Redo Edit PDF."""

import copy
import uuid
from pathlib import Path

from app.edit_pdf.models import EditorState, SignatureItem
from app.edit_pdf.renderer import PdfRenderer


class PdfEditorController:
    """State, navigasi, CRUD TTD, dan undo/redo untuk Edit PDF."""

    def __init__(self) -> None:
        self.state = EditorState()
        self.renderer = PdfRenderer()
        self._undo_stack: list[list[SignatureItem]] = []
        self._redo_stack: list[list[SignatureItem]] = []

    def open_pdf(self, path: str | Path) -> None:
        """Buka PDF dan reset state editor."""
        widths, heights, rotations = self.renderer.load(path)
        self.state.pdf_path = Path(path)
        self.state.page_count = len(widths)
        self.state.page_widths = widths
        self.state.page_heights = heights
        self.state.page_rotations = rotations
        self.state.current_page = 0
        self.state.items = []
        self.state.active_item_id = None
        self._undo_stack.clear()
        self._redo_stack.clear()

    def go_to_page(self, page_index: int) -> bool:
        """Pindah halaman aktif dan kembalikan status navigasi."""
        if self.state.page_count < 1:
            return False
        target = max(0, min(self.state.page_count - 1, int(page_index)))
        self.state.current_page = target
        return True

    def previous_page(self) -> bool:
        """Pindah ke halaman sebelumnya bila masih tersedia."""
        return self.go_to_page(self.state.current_page - 1)

    def next_page(self) -> bool:
        """Pindah ke halaman berikutnya bila masih tersedia."""
        return self.go_to_page(self.state.current_page + 1)

    def add_signature(
        self,
        image_path: str | Path,
        x_ratio: float = 0.40,
        y_ratio: float = 0.40,
        w_ratio: float = 0.20,
        h_ratio: float = 0.10,
    ) -> SignatureItem:
        """Tambahkan TTD baru dan jadikan item aktif."""
        self._checkpoint()
        item = SignatureItem(
            item_id=uuid.uuid4().hex,
            page_index=self.state.current_page,
            image_path=str(image_path),
            x_ratio=x_ratio,
            y_ratio=y_ratio,
            w_ratio=w_ratio,
            h_ratio=h_ratio,
        )
        self.state.items.append(item)
        self.state.active_item_id = item.item_id
        self._redo_stack.clear()
        return item

    def add_signature_at_point(
        self,
        image_path: str | Path,
        canvas_x_ratio: float,
        canvas_y_ratio: float,
        w_ratio: float = 0.20,
    ) -> SignatureItem:
        """Tambahkan TTD dari satu titik kanvas dan jaga batas halaman."""
        from PIL import Image

        with Image.open(image_path) as image:
            ratio = image.width / max(1, image.height)
        h_ratio = w_ratio / max(0.01, ratio)
        x = max(0.0, min(1.0 - w_ratio, canvas_x_ratio - w_ratio / 2.0))
        y = max(0.0, min(1.0 - h_ratio, canvas_y_ratio - h_ratio / 2.0))
        return self.add_signature(
            image_path=image_path,
            x_ratio=x,
            y_ratio=y,
            w_ratio=w_ratio,
            h_ratio=h_ratio,
        )

    def update_active(self, **changes) -> SignatureItem | None:
        """Perbarui properti item aktif."""
        item = self.get_active()
        if item is None:
            return None
        self._checkpoint()
        for key, value in changes.items():
            if hasattr(item, key):
                setattr(item, key, value)
        item.__post_init__()
        self._redo_stack.clear()
        return item

    def select_item(self, item_id: str | None) -> SignatureItem | None:
        """Pilih item aktif."""
        if item_id is None:
            self.state.active_item_id = None
            return None
        for item in self.state.items:
            if item.item_id == item_id:
                self.state.active_item_id = item_id
                return item
        return None

    def get_active(self) -> SignatureItem | None:
        """Ambil item aktif tanpa mengubah seleksi atau state lain."""
        item_id = self.state.active_item_id
        if item_id is None:
            return None
        return next((item for item in self.state.items if item.item_id == item_id), None)

    def items_for_page(self, page_index: int) -> list[SignatureItem]:
        """Ambil semua TTD milik satu halaman."""
        return [item for item in self.state.items if item.page_index == page_index]

    def delete_active(self) -> bool:
        """Hapus item aktif."""
        item = self.get_active()
        if item is None:
            return False
        self._checkpoint()
        self.state.items = [
            candidate for candidate in self.state.items
            if candidate.item_id != item.item_id
        ]
        self.state.active_item_id = None
        self._redo_stack.clear()
        return True

    def move_active_to_page(self, page_index: int) -> bool:
        """Pindahkan item aktif ke halaman lain."""
        item = self.get_active()
        if item is None or page_index < 0 or page_index >= self.state.page_count:
            return False
        self._checkpoint()
        item.page_index = int(page_index)
        self.state.current_page = int(page_index)
        self._redo_stack.clear()
        return True

    def undo(self) -> bool:
        """Undo perubahan state item."""
        if not self._undo_stack:
            return False
        self._redo_stack.append(copy.deepcopy(self.state.items))
        self.state.items = self._undo_stack.pop()
        self.state.active_item_id = None
        return True

    def redo(self) -> bool:
        """Redo perubahan state item."""
        if not self._redo_stack:
            return False
        self._undo_stack.append(copy.deepcopy(self.state.items))
        self.state.items = self._redo_stack.pop()
        self.state.active_item_id = None
        return True

    def close(self) -> None:
        """Tutup renderer dan lepaskan resource PDF saat editor ditutup."""
        self.renderer.close()

    def _checkpoint(self) -> None:
        """Simpan snapshot sebelum perubahan agar undo dapat dipulihkan."""
        self._undo_stack.append(copy.deepcopy(self.state.items))
        if len(self._undo_stack) > 50:
            self._undo_stack.pop(0)
