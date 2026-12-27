from __future__ import annotations

from collections import deque
from PIL import Image, ImageChops, ImageFilter, ImageOps


def trim_transparent(img: Image.Image, padding: int = 24) -> Image.Image:
    rgba = img.convert("RGBA")
    bbox = rgba.getbbox()
    if not bbox:
        return rgba
    x0, y0, x1, y1 = bbox
    w, h = rgba.size
    if (x1 - x0) < w * 0.05 and (y1 - y0) < h * 0.05:
        return rgba
    return rgba.crop((
        max(0, x0 - padding),
        max(0, y0 - padding),
        min(w, x1 + padding),
        min(h, y1 + padding),
    ))


def remove_small_specks(
    alpha: Image.Image,
    min_area: int = 1200,
    alpha_cutoff: int = 40,
    clean_border_specks: bool = True,
) -> Image.Image:
    """Menghapus komponen kecil terpisah dan noda lepas di area tepi alpha mask."""
    mask = alpha.convert("L")
    w, h = mask.size
    if w * h == 0:
        return mask

    px = mask.load()
    visited = bytearray(w * h)
    out = mask.copy()
    o_px = out.load()

    components: list[tuple[list[int], int, tuple[int, int, int, int]]] = []

    for y in range(h):
        row_offset = y * w
        for x in range(w):
            idx = row_offset + x
            if visited[idx] or px[x, y] < alpha_cutoff:
                continue

            queue = deque([idx])
            visited[idx] = 1
            coords: list[int] = []
            min_x = max_x = x
            min_y = max_y = y

            while queue:
                curr = queue.popleft()
                coords.append(curr)
                cx = curr % w
                cy = curr // w
                if cx < min_x:
                    min_x = cx
                if cx > max_x:
                    max_x = cx
                if cy < min_y:
                    min_y = cy
                if cy > max_y:
                    max_y = cy

                if cx > 0:
                    n = curr - 1
                    if not visited[n] and px[cx - 1, cy] >= alpha_cutoff:
                        visited[n] = 1
                        queue.append(n)
                if cx + 1 < w:
                    n = curr + 1
                    if not visited[n] and px[cx + 1, cy] >= alpha_cutoff:
                        visited[n] = 1
                        queue.append(n)
                if cy > 0:
                    n = curr - w
                    if not visited[n] and px[cx, cy - 1] >= alpha_cutoff:
                        visited[n] = 1
                        queue.append(n)
                if cy + 1 < h:
                    n = curr + w
                    if not visited[n] and px[cx, cy + 1] >= alpha_cutoff:
                        visited[n] = 1
                        queue.append(n)

            components.append((coords, len(coords), (min_x, min_y, max_x, max_y)))

    if not components:
        return mask

    largest_area = max(area for _, area, _ in components)
    cutoff_area = min(min_area, max(64, largest_area // 6))

    inner_x0, inner_y0 = int(w * 0.12), int(h * 0.12)
    inner_x1, inner_y1 = int(w * 0.88), int(h * 0.88)

    for coords, area, (bx0, by0, bx1, by1) in components:
        if area == largest_area:
            continue
        is_outside_center = (
            bx1 < inner_x0 or bx0 > inner_x1 or by1 < inner_y0 or by0 > inner_y1
        )
        if area < cutoff_area or (
            clean_border_specks and is_outside_center and area < largest_area // 2
        ):
            for idx in coords:
                o_px[idx % w, idx // w] = 0

    return out


def remove_signature_bg(
    img: Image.Image,
    threshold: int = 185,
    feather: float = 0.6,
    ink_mode: str = "original",
    bg_flatten: bool = True,
    auto_trim: bool = True,
    clean_specks: bool = True,
    clean_border_specks: bool = True,
    min_speck_area: int = 1200,
) -> Image.Image:
    rgba = img.convert("RGBA")
    gray = rgba.convert("L")
    w, h = rgba.size

    if bg_flatten:
        bg_est = gray.filter(ImageFilter.GaussianBlur(radius=60))
        shadow = ImageChops.subtract(bg_est, gray)
        hist = bg_est.histogram()
        total = max(1, w * h)
        acc = 0
        bg_level = 240
        for idx in range(255, -1, -1):
            acc += hist[idx]
            if acc >= total * 0.5:
                bg_level = max(160, idx)
                break
        lift = max(0, 255 - bg_level)
        work = gray.point(lambda p: min(255, p + lift))
        work = ImageChops.subtract(work, shadow.point(lambda s: min(255, s // 2)))
    else:
        work = gray

    cutoff = max(20, min(250, int(threshold)))
    soft_band = 35
    low = max(0, cutoff - soft_band)

    def to_alpha(p: int) -> int:
        if p >= cutoff:
            return 0
        if p <= low:
            return 255
        return int(((cutoff - p) / soft_band) * 255)

    alpha = work.point(to_alpha)

    if feather > 0:
        alpha = alpha.filter(ImageFilter.GaussianBlur(radius=min(1.2, feather * 0.5)))
        alpha = alpha.point(lambda v: 0 if v < 24 else (255 if v > 220 else v))

    if clean_specks:
        cleaned = remove_small_specks(
            alpha,
            min_area=min_speck_area,
            clean_border_specks=clean_border_specks,
        )
        if cleaned.getbbox() is not None:
            alpha = cleaned

    if alpha.getbbox() is None:
        alpha = gray.point(lambda p: 255 if p < 220 else 0)

    if ink_mode == "black":
        out = Image.new("RGBA", (w, h), (15, 15, 15, 255))
    elif ink_mode == "blue":
        out = Image.new("RGBA", (w, h), (20, 48, 120, 255))
    else:
        rgb = ImageOps.autocontrast(rgba.convert("RGB"), cutoff=1)
        out = rgb.convert("RGBA")

    out.putalpha(alpha)

    if auto_trim:
        out = trim_transparent(out, padding=24)

    return out