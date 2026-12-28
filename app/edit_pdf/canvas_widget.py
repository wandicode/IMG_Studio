from __future__ import annotations
"""Kanvas interaktif untuk halaman PDF dan item TTD."""

import copy
from typing import Callable

import customtkinter as ctk
from PIL import Image, ImageTk
from tkinter import Canvas, Scrollbar

from app.edit_pdf.controller import PdfEditorController
from app.edit_pdf.models import SignatureItem


class PdfCanvasView(ctk.CTkFrame):
    """Kanvas PDF aktif dengan layer PDF dan TTD terpisah."""

    def __init__(
        self,
        master,
        controller: PdfEditorController,
        on_selection_changed: Callable[[], None] | None = None,
        on_items_changed: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(master, fg_color=("gray88", "gray17"), corner_radius=8)
        self.controller = controller
        self.on_selection_changed = on_selection_changed
        self.on_items_changed = on_items_changed
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._canvas = Canvas(
            self,
            width=600,
            height=800,
            background="#CFCFCF",
            highlightthickness=1,
            highlightbackground="#777777",
        )
        self._v_scroll = Scrollbar(
            self,
            orient="vertical",
            command=self._canvas.yview,
        )
        self._canvas.configure(yscrollcommand=self._v_scroll.set)
        self._canvas.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=12)
        self._v_scroll.grid(row=0, column=1, sticky="ns", padx=(0, 12), pady=12)
        self._photo_refs: dict[str, ImageTk.PhotoImage] = {}
        self._dragging = False
        self._drag_mode: str | None = None
        self._drag_start: tuple[float, float] | None = None
        self._drag_snapshot: SignatureItem | None = None
        self._rendered_image: Image.Image | None = None
        self._page_width_px: int = 600
        self._page_height_px: int = 800
        self._auto_scroll_id: str | None = None
        self._last_pointer_x: int | None = None
        self._last_pointer_y: int | None = None

        self._canvas.bind("<ButtonPress-1>", self._on_press)
        self._canvas.bind("<B1-Motion>", self._on_drag)
        self._canvas.bind("<ButtonRelease-1>", self._on_release)
        self._canvas.bind("<Enter>", self._bind_mouse_wheel)
        self._canvas.bind("<Leave>", self._unbind_mouse_wheel)
        self.bind("<Configure>", self._on_resize)
        self._draw_empty_state()

    def _draw_empty_state(self) -> None:
        """Tampilkan dropzone kosong sebelum PDF dibuka."""
        width = max(300, int(self.winfo_width() or 600))
        height = max(240, int(self.winfo_height() or 500))
        self._canvas.create_rectangle(
            28,
            28,
            width - 28,
            height - 28,
            outline="#5B5B64",
            dash=(8, 6),
            width=2,
            tags=("empty_state",),
        )
        self._canvas.create_text(
            width // 2,
            height // 2,
            text="Buka PDF untuk mulai mengedit\natau seret file PDF ke area ini",
            fill="#A1A1AA",
            justify="center",
            font=("Segoe UI", 14),
            tags=("empty_state",),
        )

    def render_page(self, page_image: Image.Image) -> None:
        """Render halaman PDF bawah dan pertahankan referensi image."""
        self._rendered_image = page_image
        photo = ImageTk.PhotoImage(page_image)
        self._photo_refs["pdf_page"] = photo
        self._page_width_px = page_image.width
        self._page_height_px = page_image.height
        viewport_width = max(300, min(page_image.width, self.winfo_width() - 40))
        viewport_height = max(300, min(page_image.height, self.winfo_height() - 24))
        self._canvas.configure(
            width=viewport_width,
            height=viewport_height,
        )
        self._canvas.delete("all")
        self._canvas.create_image(
            0,
            0,
            anchor="nw",
            image=photo,
            tags=("pdf_page",),
        )
        self._canvas.yview_moveto(0)
        self._update_scrollregion()
        self.redraw_signatures()

    def _update_scrollregion(self) -> None:
        """Perbarui batas scroll dari bounding box aktual; alasan utamanya agar
        area halaman penuh tetap dapat digulir setelah zoom atau resize."""
        bbox = self._canvas.bbox("all")
        if bbox is None:
            self._canvas.configure(scrollregion=(0, 0, 600, 800))
            return
        x1 = max(bbox[2], self._canvas.winfo_width())
        y1 = max(bbox[3], self._canvas.winfo_height())
        self._canvas.configure(scrollregion=(0, 0, x1, y1))

    def _on_resize(self, event) -> None:
        """Sinkronkan scrollregion setelah ukuran viewport berubah."""
        self.after_idle(self._update_scrollregion)

    def _bind_mouse_wheel(self, event) -> None:
        """Aktifkan wheel hanya saat pointer berada pada kanvas PDF."""
        self._canvas.bind_all("<MouseWheel>", self._on_mouse_wheel)

    def _unbind_mouse_wheel(self, event) -> None:
        """Lepaskan binding wheel agar tidak menambah scroll ke widget lain."""
        self._canvas.unbind_all("<MouseWheel>")

    def _on_mouse_wheel(self, event) -> None:
        """Gulirkan satu viewport PDF tanpa mengubah halaman aktif."""
        if event.delta:
            direction = -1 if event.delta > 0 else 1
            self._canvas.yview_scroll(direction * 3, "units")

    def redraw_signatures(self) -> None:
        """Redraw TTD dan hitboxnya sebagai satu unit, sehingga gambar, border,
        serta handle tidak boleh menggunakan ukuran atau posisi yang berbeda."""
        self._canvas.delete("ttd_item")
        page_index = self.controller.state.current_page
        for item in self.controller.items_for_page(page_index):
            try:
                with Image.open(item.image_path) as source:
                    rgba = source.convert("RGBA")
                if item.rotation:
                    rgba = rgba.rotate(
                        -item.rotation,
                        resample=Image.Resampling.BICUBIC,
                        expand=True,
                    )
                if item.opacity < 1.0:
                    alpha = rgba.getchannel("A").point(
                        lambda value: int(value * item.opacity)
                    )
                    rgba.putalpha(alpha)

                width = max(8, int(item.w_ratio * self._page_width_px))
                height = max(8, int(item.h_ratio * self._page_height_px))
                rgba = rgba.resize((width, height), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(rgba)
                key = f"ttd:{item.item_id}"
                self._photo_refs[key] = photo
                x = int(item.x_ratio * self._page_width_px)
                y = int(item.y_ratio * self._page_height_px)
                image_id = self._canvas.create_image(
                    x,
                    y,
                    anchor="nw",
                    image=photo,
                    tags=("ttd_item", f"item:{item.item_id}", "signature_image"),
                )

                right = x + width
                bottom = y + height
                outline = "#FDE047" if item.item_id == self.controller.state.active_item_id else "#9CA3AF"
                self._canvas.create_rectangle(
                    x,
                    y,
                    right,
                    bottom,
                    outline=outline,
                    width=2,
                    tags=("ttd_item", f"item:{item.item_id}", "item_outline"),
                )
                handle = 12
                self._canvas.create_rectangle(
                    right - handle,
                    bottom - handle,
                    right,
                    bottom,
                    fill="#FDE047",
                    outline="#713F12",
                    tags=("ttd_item", f"item:{item.item_id}", "resize_handle"),
                )
                self._canvas.lower(image_id)
            except Exception:
                continue

        self._canvas.tag_raise("ttd_item")
        self._canvas.tag_lower("pdf_page")
        self.after_idle(self._update_scrollregion)

    def _item_at(self, event_x: int, event_y: int) -> SignatureItem | None:
        """Temukan item TTD yang berpotongan dengan titik canvas."""
        overlapping = self._canvas.find_overlapping(
            event_x - 3,
            event_y - 3,
            event_x + 3,
            event_y + 3,
        )
        for canvas_item in reversed(overlapping):
            tags = self._canvas.gettags(canvas_item)
            for tag in tags:
                if tag.startswith("item:"):
                    item_id = tag.split(":", 1)[1]
                    return next(
                        (
                            item
                            for item in self.controller.state.items
                            if item.item_id == item_id
                        ),
                        None,
                    )
        return None

    def _on_press(self, event) -> None:
        """Pilih item dan tentukan mode gerak atau resize sebelum drag."""
        canvas_x = int(event.x)
        canvas_y = int(self._canvas.canvasy(event.y))
        item = self._item_at(canvas_x, canvas_y)
        if item is not None:
            tags_hit = self._canvas.find_overlapping(
                canvas_x - 3,
                canvas_y - 3,
                canvas_x + 3,
                canvas_y + 3,
            )
            resize = any(
                "resize_handle" in self._canvas.gettags(canvas_item)
                for canvas_item in tags_hit
            )
            self.controller.select_item(item.item_id)
            self.controller._checkpoint()
            self._dragging = True
            self._drag_mode = "resize" if resize else "move"
            self._drag_start = (float(canvas_x), float(canvas_y))
            self._drag_snapshot = copy.deepcopy(item)
            self.redraw_signatures()
            if self.on_selection_changed is not None:
                self.on_selection_changed()
            return

    def _on_drag(self, event) -> None:
        """Perbarui posisi atau ukuran item sambil menjaga rasio halaman."""
        if not self._dragging or self._drag_start is None or self._drag_snapshot is None:
            return
        canvas_x = int(event.x)
        canvas_y = int(self._canvas.canvasy(event.y))
        canvas_x = max(0, min(self._page_width_px, canvas_x))
        canvas_y = max(0, min(self._page_height_px, canvas_y))
        self._apply_drag_position(canvas_x, canvas_y)
        self._last_pointer_x = int(event.x)
        self._last_pointer_y = int(event.y)
        self._start_auto_scroll()

    def _apply_drag_position(self, canvas_x: int, canvas_y: int) -> None:
        """Proyeksikan delta pointer ke rasio koordinat halaman dan clamp batas."""
        if self._drag_snapshot is None or self._drag_start is None:
            return
        item = self.controller.get_active()
        if item is None:
            return
        canvas_width = max(1, self._page_width_px)
        canvas_height = max(1, self._page_height_px)
        dx = (canvas_x - self._drag_start[0]) / canvas_width
        dy = (canvas_y - self._drag_start[1]) / canvas_height

        if self._drag_mode == "move":
            item.x_ratio = max(0.0, min(1.0 - item.w_ratio, self._drag_snapshot.x_ratio + dx))
            item.y_ratio = max(0.0, min(1.0 - item.h_ratio, self._drag_snapshot.y_ratio + dy))
        elif self._drag_mode == "resize":
            new_width = max(0.02, min(0.9, self._drag_snapshot.w_ratio + dx))
            try:
                with Image.open(item.image_path) as source:
                    ratio = source.width / max(1, source.height)
                new_height_px = new_width * canvas_width / max(0.01, ratio)
                new_height = max(0.02, min(0.9, new_height_px / canvas_height))
            except Exception:
                new_height = max(0.02, min(0.9, self._drag_snapshot.h_ratio + dy))
            item.w_ratio = min(new_width, 1.0 - item.x_ratio)
            item.h_ratio = min(new_height, 1.0 - item.y_ratio)

        self.redraw_signatures()
        if self.on_items_changed is not None:
            self.on_items_changed()

    def resize_active_width(self, target_width_px: float) -> bool:
        """Resize item aktif proporsional dari ukuran piksel target kanvas."""
        item = self.controller.get_active()
        if item is None:
            return False
        try:
            from app.edit_pdf.models import signature_pixel_size

            _, _, w_ratio, h_ratio = signature_pixel_size(
                item.image_path,
                target_width_px,
                self._page_width_px,
                self._page_height_px,
            )
            item.w_ratio = min(w_ratio, 1.0 - item.x_ratio)
            item.h_ratio = min(h_ratio, 1.0 - item.y_ratio)
            item.__post_init__()
            self.redraw_signatures()
            return True
        except Exception:
            return False

    def _start_auto_scroll(self) -> None:
        """Mulai auto-scroll berulang saat drag mendekati tepi viewport."""
        if self._auto_scroll_id is not None:
            return
        self._auto_scroll_id = self.after(35, self._repeat_auto_scroll)

    def _repeat_auto_scroll(self) -> None:
        """Geser viewport dan sesuaikan posisi item saat drag berada di tepi."""
        # Auto-scroll hanya dibutuhkan saat pointer berada dekat tepi viewport;
        # posisi item tetap diproyeksi ke koordinat halaman agar scroll tidak
        # menggeser TTD secara tidak terkontrol.
        self._auto_scroll_id = None
        if not self._dragging or self._last_pointer_y is None:
            return
        pointer_y = self._last_pointer_y
        pointer_x = self._last_pointer_x or 0
        viewport_height = max(1, self._canvas.winfo_height())
        direction = 0
        if pointer_y <= 24:
            direction = -1
        elif pointer_y >= viewport_height - 24:
            direction = 1
        if direction:
            self._canvas.yview_scroll(direction, "units")
            canvas_x = int(pointer_x)
            canvas_y = int(self._canvas.canvasy(pointer_y))
            canvas_y = max(0, min(self._page_height_px, canvas_y))
            self._apply_drag_position(canvas_x, canvas_y)
            self._auto_scroll_id = self.after(35, self._repeat_auto_scroll)

    def _on_release(self, event) -> None:
        """Hentikan drag/resize dan batalkan callback auto-scroll."""
        if self._auto_scroll_id is not None:
            try:
                self.after_cancel(self._auto_scroll_id)
            except Exception:
                pass
            self._auto_scroll_id = None
        self._last_pointer_y = None
        self._last_pointer_x = None
        self._dragging = False
        self._drag_mode = None
        self._drag_start = None
        self._drag_snapshot = None
