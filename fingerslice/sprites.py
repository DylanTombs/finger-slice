"""Emoji + text sprites (BGRA numpy arrays) and alpha blitting."""
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import config as C


def _to_bgra(img: Image.Image) -> np.ndarray:
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGBA2BGRA)


def _pad_square(img: np.ndarray) -> np.ndarray:
    """Pad so the sprite can rotate without clipping its corners."""
    h, w = img.shape[:2]
    side = int(np.ceil(np.hypot(h, w))) + 2
    out = np.zeros((side, side, 4), np.uint8)
    y, x = (side - h) // 2, (side - w) // 2
    out[y:y + h, x:x + w] = img
    return out


@lru_cache(maxsize=None)
def _emoji_base(ch: str) -> np.ndarray:
    font = ImageFont.truetype(C.EMOJI_FONT, C.EMOJI_PX)
    canvas = Image.new("RGBA", (C.EMOJI_PX * 2, C.EMOJI_PX * 2), (0, 0, 0, 0))
    ImageDraw.Draw(canvas).text((C.EMOJI_PX, C.EMOJI_PX), ch, font=font, embedded_color=True, anchor="mm")
    box = canvas.getbbox()
    if box is None:
        raise RuntimeError(f"Emoji {ch!r} rendered empty: is {C.EMOJI_FONT} available?")
    return _to_bgra(canvas.crop(box))


@lru_cache(maxsize=512)
def emoji(ch: str, radius: int) -> np.ndarray:
    """Emoji scaled so its longest side is 2*radius, padded square."""
    base = _emoji_base(ch)
    h, w = base.shape[:2]
    k = 2 * max(radius, 4) / max(h, w)
    size = (max(1, round(w * k)), max(1, round(h * k)))
    return _pad_square(cv2.resize(base, size, interpolation=cv2.INTER_AREA))


def rotated(img: np.ndarray, rot: float) -> np.ndarray:
    """Rotate clockwise on screen by rot radians (y-down coords)."""
    if abs(rot) < 1e-3:
        return img
    h, w = img.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), -np.degrees(rot), 1.0)
    return cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


def halves(ch: str, radius: int, rel_rot: float, juice: tuple) -> tuple:
    """Cut a fruit sprite along its horizontal axis: (top, bottom) with juicy cut faces."""
    img = rotated(emoji(ch, radius), rel_rot)
    c = img.shape[0] // 2
    span, thick = int(radius * 0.5), max(2, int(radius * 0.14))

    def piece(keep_top: bool) -> np.ndarray:
        out = img.copy()
        if keep_top:
            out[c:, :, 3] = 0
        else:
            out[:c, :, 3] = 0
        cv2.line(out, (c - span, c), (c + span, c), (*juice, 255), thick, cv2.LINE_AA)
        cv2.line(out, (c - span, c), (c + span, c), (255, 255, 255, 170), max(1, thick // 3), cv2.LINE_AA)
        return out

    return piece(True), piece(False)


def blit(dst: np.ndarray, src: np.ndarray, cx: float, cy: float, alpha: float = 1.0) -> None:
    """Alpha-blend a BGRA sprite centred at (cx, cy) onto a BGR frame, clipped to bounds."""
    h, w = src.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    dx0, dy0 = max(x0, 0), max(y0, 0)
    dx1, dy1 = min(x0 + w, dst.shape[1]), min(y0 + h, dst.shape[0])
    if dx0 >= dx1 or dy0 >= dy1:
        return
    s = src[dy0 - y0:dy1 - y0, dx0 - x0:dx1 - x0]
    a = s[..., 3:4].astype(np.float32) * (alpha / 255.0)
    roi = dst[dy0:dy1, dx0:dx1]
    roi[:] = (s[..., :3] * a + roi * (1 - a)).astype(np.uint8)


@lru_cache(maxsize=16)
def _font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    for path in C.FONT_PATHS[kind]:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


@lru_cache(maxsize=512)
def text(s: str, size: int, color: tuple, kind: str = "title") -> np.ndarray:
    font = _font(kind, size)
    stroke = max(2, size // 9)
    l, t, r, b = font.getbbox(s, stroke_width=stroke)
    img = Image.new("RGBA", (r - l + 4, b - t + 4), (0, 0, 0, 0))
    rgb = (color[2], color[1], color[0], 255)
    ImageDraw.Draw(img).text((2 - l, 2 - t), s, font=font, fill=rgb, stroke_width=stroke, stroke_fill=(0, 6, 14, 210))
    return _to_bgra(img)


def draw_text(dst, s, x, y, size, color, kind="title", align="left", alpha=1.0) -> None:
    spr = text(s, int(size), color, kind)
    w = spr.shape[1]
    cx = {"left": x + w / 2, "center": x, "right": x - w / 2}[align]
    blit(dst, spr, cx, y, alpha)


def panel(dst, x0, y0, x1, y1, radius, color, alpha) -> None:
    """Translucent rounded rectangle, blended in place."""
    x0, y0 = max(int(x0), 0), max(int(y0), 0)
    x1, y1 = min(int(x1), dst.shape[1]), min(int(y1), dst.shape[0])
    if x0 >= x1 or y0 >= y1:
        return
    roi = dst[y0:y1, x0:x1]
    paint = roi.copy()
    w, h = x1 - x0, y1 - y0
    r = max(1, min(int(radius), w // 2, h // 2))
    cv2.rectangle(paint, (r, 0), (w - r, h), color, -1)
    cv2.rectangle(paint, (0, r), (w, h - r), color, -1)
    for cx, cy in ((r, r), (w - r - 1, r), (r, h - r - 1), (w - r - 1, h - r - 1)):
        cv2.circle(paint, (cx, cy), r, color, -1, cv2.LINE_AA)
    cv2.addWeighted(paint, alpha, roi, 1 - alpha, 0, dst=roi)
