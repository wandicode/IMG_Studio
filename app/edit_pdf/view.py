from __future__ import annotations
"""Koordinator tipis panel dan state tampilan Edit PDF."""

from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from app.edit_pdf.controller import PdfEditorController
from app.edit_pdf.exporter import PdfExporter
from app.edit_pdf.models import validate_png
from app.edit_pdf.view_parts import (
    CenterCanvasPanel,
    LeftControlsPanel,
    RightItemsPanel,
    ToolbarPanel,
)
from app.ui.theme_orange import CARD_BG, HAIRLINE_BORDER
from app.ui.notifications import show_error, show_info, show_warning


class EditPdfTabView(ctk.CTkFrame):
    """Koordinator tipis tab Edit PDF untuk panel UI modular."""

    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master, fg_color="transparent")
        self.controller = PdfEditorController()
        self.exporter = PdfExporter()
        self._zoom_after_id: str | None = None
        self._thumbnail_after_id: str | None = None
        self._thumbnail_next_index: int = 0
        self._internal_signatures: dict[str, Path] = {}
        self._build_layout()

    def _build_layout(self) -> None:
        """Rakit panel kiri, tengah, kanan, dan toolbar menjadi satu tab."""
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.left_panel = LeftControlsPanel(
            self,
            on_open_pdf=self._open_pdf,
            on_internal_signature=self._stamp_internal_signature,
            on_external_signature=self._pick_external_signature,
            on_width_change=self._update_active_width,
            on_rotation_change=self._update_active_rotation,
            on_opacity_change=self._update_active_opacity,
        )
        self.left_panel.grid(row=0, column=0, sticky="ns", padx=(0, 10))

        center_container = ctk.CTkFrame(
            self,
            corner_radius=12,
            fg_color=CARD_BG,
            border_width=1,
            border_color=HAIRLINE_BORDER,
        )
        center_container.grid(row=0, column=1, sticky="nsew")
        center_container.grid_columnconfigure(0, weight=1)
        center_container.grid_rowconfigure(1, weight=1)

        self.toolbar_panel = ToolbarPanel(
            center_container,
            on_previous=self._previous_page,
            on_next=self._next_page,
            on_zoom_drag=self._zoom_drag,
            on_zoom_commit=self._zoom_commit,
            on_undo=self._undo,
            on_redo=self._redo,
            on_delete=self._delete_active,
            on_save=self._save_pdf,
        )
        self.toolbar_panel.grid(row=0, column=0, sticky="ew", padx=10, pady=(8, 4))

        self.center_panel = CenterCanvasPanel(
            center_container,
            self.controller,
            on_page_selected=self._go_to_page,
            on_selection_changed=self._sync_active_controls,
            on_items_changed=self._refresh_item_list,
        )
        self.center_panel.grid(row=1, column=0, sticky="nsew")

        self.right_panel = RightItemsPanel(
            self,
            self.controller,
            on_select_item=self._select_item,
            on_move_page=self._move_active_to_page,
        )
        self.right_panel.grid(row=0, column=2, sticky="ns", padx=(10, 0))

        self._discover_internal_signatures()
        self.left_panel.set_internal_signatures(self._internal_signatures)

    def _discover_internal_signatures(self) -> None:
        project_root = Path(__file__).resolve().parents[2]
        candidates: list[Path] = []
        for root in (project_root, project_root / "app"):
            if root.exists():
                candidates.extend(root.glob("*.png"))
                candidates.extend(root.rglob("*.png"))

        unique: dict[str, Path] = {}
        for path in sorted(set(candidates), key=lambda item: str(item).lower()):
            label = (
                path.name
                if not path.name.lower().startswith("snake")
                else f"TTD internal: {path.name}"
            )
            unique[label] = path
        self._internal_signatures = unique

    def _open_pdf(self) -> None:
        """Buka PDF, reset thumbnail lama, dan render halaman awal."""
        path = filedialog.askopenfilename(
            title="Pilih PDF",
            filetypes=[("PDF Document", "*.pdf"), ("Semua file", "*.*")],
        )
        if not path:
            return
        try:
            self.controller.open_pdf(path)
            state = self.controller.state
            self._cancel_thumbnail_loader()
            self.right_panel.set_page_values(state.page_count)
            self.center_panel.thumbnail_strip.clear()
            self._thumbnail_next_index = 0
            self._load_next_thumbnail()
            self._go_to_page(0)
        except Exception as exc:
            show_error("Gagal Membuka PDF", "PDF belum dapat dibuka. Pilih file PDF yang valid.", self)

    def _cancel_thumbnail_loader(self) -> None:
        # Loader thumbnail harus dibatalkan saat dokumen diganti agar callback
        # lama tidak menambahkan halaman milik PDF sebelumnya.
        if self._thumbnail_after_id is not None:
            try:
                self.after_cancel(self._thumbnail_after_id)
            except Exception:
                pass
            self._thumbnail_after_id = None

    def _load_next_thumbnail(self) -> None:
        """Render thumbnail bertahap; ini menghindari beban memori sekaligus
        agar jendela tetap responsif pada PDF dengan banyak halaman."""
        state = self.controller.state
        if self._thumbnail_next_index >= state.page_count:
            self._thumbnail_after_id = None
            return
        index = self._thumbnail_next_index
        try:
            thumb = self.controller.renderer.render_thumbnail(index)
            self.center_panel.thumbnail_strip.add_page(
                index,
                thumb,
                selected=index == state.current_page,
            )
        except Exception:
            pass
        self._thumbnail_next_index += 1
        self._thumbnail_after_id = self.after(12, self._load_next_thumbnail)

    def _stamp_internal_signature(self, label: str) -> None:
        path = self._internal_signatures.get(label)
        if path is not None:
            self._stamp_signature(path)

    def _pick_external_signature(self) -> None:
        path = filedialog.askopenfilename(
            title="Pilih PNG Tanda Tangan",
            filetypes=[("PNG Transparan", "*.png"), ("Semua file", "*.*")],
        )
        if not path:
            return
        try:
            self._stamp_signature(validate_png(path))
        except Exception as exc:
            show_error("PNG Tidak Valid", "File PNG belum dapat digunakan. Pilih gambar dengan format PNG yang valid.", self)

    def _stamp_signature(self, path: Path) -> None:
        if self.controller.state.page_count < 1:
            show_warning("PDF Belum Dibuka", "Buka PDF terlebih dahulu.", self)
            return
        try:
            self.controller.add_signature(
                path,
                x_ratio=0.40,
                y_ratio=0.72,
                w_ratio=0.20,
                h_ratio=0.10,
            )
            self._sync_active_controls()
            self.center_panel.canvas_view.redraw_signatures()
            self._refresh_item_list()
        except Exception as exc:
            show_error("Gagal Menempatkan TTD", "TTD belum dapat ditempatkan. Pilih PNG lalu coba lagi.", self)

    def _go_to_page(self, page_index: int) -> None:
        """Sinkronkan controller, label, thumbnail, dan kanvas untuk satu halaman."""
        if not self.controller.go_to_page(page_index):
            return
        state = self.controller.state
        self.toolbar_panel.set_page_label(page_index, state.page_count)
        self.center_panel.thumbnail_strip.set_selected(page_index)
        try:
            image = self.controller.renderer.render_preview(
                page_index,
                state.zoom,
            )
            self.center_panel.canvas_view.render_page(image)
        except Exception as exc:
            show_error("Gagal Memuat Halaman", "Halaman PDF belum dapat ditampilkan. Coba buka PDF kembali.", self)
        self._sync_active_controls()

    def _previous_page(self) -> None:
        if self.controller.previous_page():
            self._go_to_page(self.controller.state.current_page)

    def _next_page(self) -> None:
        if self.controller.next_page():
            self._go_to_page(self.controller.state.current_page)

    def _zoom_drag(self, value: float) -> None:
        """Render preview cepat saat slider digeser tanpa menunggu commit."""
        zoom = max(0.5, min(2.0, float(value) / 100.0))
        self.controller.state.zoom = zoom
        if self.controller.state.page_count < 1:
            return
        try:
            preview = self.controller.renderer.render_preview(
                self.controller.state.current_page,
                zoom,
            )
            self.center_panel.canvas_view.render_page(preview)
        except Exception:
            pass

    def _zoom_commit(self, zoom: float) -> None:
        """Render halaman tajam setelah jeda zoom untuk mengurangi beban slider."""
        self.controller.state.zoom = zoom
        state = self.controller.state
        if state.page_count < 1:
            return
        try:
            sharp = self.controller.renderer.render_sharp(
                state.current_page,
                state.zoom,
            )
            self.center_panel.canvas_view.render_page(sharp)
        except Exception as exc:
            show_error("Gagal Memperbesar Tampilan", "Tampilan belum dapat diperbarui. Coba atur zoom kembali.", self)

    def _undo(self) -> None:
        if self.controller.undo():
            self.center_panel.canvas_view.redraw_signatures()
            self._refresh_item_list()
            self._sync_active_controls()

    def _redo(self) -> None:
        if self.controller.redo():
            self.center_panel.canvas_view.redraw_signatures()
            self._refresh_item_list()
            self._sync_active_controls()

    def _delete_active(self) -> None:
        if self.controller.delete_active():
            self.center_panel.canvas_view.redraw_signatures()
            self._refresh_item_list()
            self._sync_active_controls()

    def _move_active_to_page(self, value: str) -> None:
        target = max(
            0,
            min(self.controller.state.page_count - 1, int(value) - 1),
        )
        if self.controller.move_active_to_page(target):
            self._refresh_item_list()
            self._go_to_page(target)
            self.right_panel.set_move_page(target)

    def _update_active_width(self, value: float) -> None:
        """Ubah ukuran item aktif secara proporsional terhadap halaman canvas."""
        item = self.controller.get_active()
        if item is None:
            return
        if not self.center_panel.canvas_view.resize_active_width(float(value)):
            return
        self._refresh_item_list()

    def _update_active_rotation(self, value: str) -> None:
        item = self.controller.get_active()
        if item is None:
            return
        self.controller.update_active(rotation=int(value.replace("°", "")))
        self.center_panel.canvas_view.redraw_signatures()

    def _update_active_opacity(self, value: float) -> None:
        item = self.controller.get_active()
        if item is None:
            return
        self.controller.update_active(opacity=float(value) / 100.0)
        self.center_panel.canvas_view.redraw_signatures()

    def _sync_active_controls(self) -> None:
        item = self.controller.get_active()
        if item is None:
            self.right_panel.set_move_page(
                self.controller.state.current_page
            )
            return
        canvas_width = max(1, self.center_panel.canvas_view._page_width_px)
        self.left_panel.sync_signature_controls(
            width=item.w_ratio * canvas_width,
            rotation=item.rotation,
            opacity=item.opacity,
        )
        self.right_panel.set_move_page(item.page_index)

    def _refresh_item_list(self) -> None:
        self.right_panel.refresh_items()

    def _select_item(self, item_id: str) -> None:
        item = self.controller.select_item(item_id)
        if item is None:
            return
        self._go_to_page(item.page_index)
        self._sync_active_controls()
        self._refresh_item_list()
        self.center_panel.canvas_view.redraw_signatures()

    def _save_pdf(self) -> None:
        """Validasi state editor lalu ekspor PDF baru melalui exporter."""
        state = self.controller.state
        if state.pdf_path is None:
            show_warning("PDF Belum Dibuka", "Buka PDF terlebih dahulu.", self)
            return
        if not state.items:
            show_warning("Belum Ada TTD", "Belum ada penempatan TTD pada PDF.", self)
            return
        output = filedialog.asksaveasfilename(
            title="Simpan PDF Hasil Edit",
            initialfile=f"{state.pdf_path.stem}_edit.pdf",
            defaultextension=".pdf",
            filetypes=[("PDF Document", "*.pdf")],
        )
        if not output:
            return
        try:
            saved = self.exporter.export(
                state.pdf_path,
                output,
                state.items,
                state.page_widths,
                state.page_heights,
                state.page_rotations,
            )
            show_info("Berhasil", f"PDF tersimpan di:\n{saved}", self)
        except Exception as exc:
            show_error("Gagal Menyimpan PDF", "PDF belum dapat disimpan. Pilih lokasi atau nama file lain.", self)

    def destroy(self) -> None:
        """Batalkan loader dan tutup renderer saat tab dihancurkan."""
        self._cancel_thumbnail_loader()
        self.controller.close()
        super().destroy()
