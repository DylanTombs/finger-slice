"""Game UI: score card, lives, popups, menu and game-over screens."""
import math

import cv2

from . import config as C
from .sprites import blit, draw_text, emoji, panel

AA = cv2.LINE_AA
POP_IN = 0.12  # seconds for popups to scale in


def _life_icon(frame, x, y, k, lost):
    cv2.circle(frame, (x, y), k + 4, C.RED if lost else (255, 255, 255), -1, AA)
    cv2.circle(frame, (x, y), k + 4, C.INK, 2, AA)
    col = (255, 255, 255) if lost else C.RED
    d = int(k * 0.55)
    cv2.line(frame, (x - d, y - d), (x + d, y + d), col, 4, AA)
    cv2.line(frame, (x + d, y - d), (x - d, y + d), col, 4, AA)


def _score_card(frame, s):
    R = s.R
    w = int(R * 2.6 + len(str(s.score)) * R * 0.62)
    panel(frame, 24, 22, 24 + w, 22 + int(R * 2.05), int(R * 0.45), C.INK, 0.55)
    blit(frame, emoji(C.FRUITS[0][0], int(R * 0.5)), 24 + R * 0.85, 22 + R * 0.8)
    draw_text(frame, str(s.score), 24 + R * 1.55, 22 + R * 0.8, int(R * 1.05), C.WHITE)
    draw_text(frame, f"BEST {s.best}", 24 + R * 0.45, 22 + R * 1.62, int(R * 0.36), C.MUTED)


def _lives(frame, s):
    R, W = s.R, s.W
    k = int(R * 0.3)
    gap = int(R * 0.95)
    x1 = W - 24
    x0 = x1 - gap * C.LIVES - int(R * 0.2)
    panel(frame, x0, 22, x1, 22 + int(R * 1.3), int(R * 0.45), C.INK, 0.55)
    for i in range(C.LIVES):
        lost = i >= s.lives
        _life_icon(frame, x0 + int(R * 0.6) + i * gap, 22 + int(R * 0.65), k, lost)


def _popups(frame, s):
    for p in s.popups:
        grow = min(1.0, p.age / POP_IN)
        size = max(8, int(p.size * (0.6 + 0.4 * grow + 0.15 * math.sin(grow * math.pi))))
        draw_text(frame, p.text, p.x, p.y, size, p.color, align="center", alpha=min(1.0, 3 * (1 - p.age / p.life)))


def _start_ring(frame, f, t):
    r = int(f.r * 1.35)
    base = math.degrees(t * 0.8)
    for i in range(16):
        a0 = base + i * 22.5
        cv2.ellipse(frame, (int(f.x), int(f.y)), (r, r), 0, a0, a0 + 12, C.WHITE, 4, AA)


def draw_ui(frame, s) -> None:
    R, W, H = s.R, s.W, s.H
    _popups(frame, s)
    if s.mode == "play":
        _score_card(frame, s)
        _lives(frame, s)
        return
    start = next((f for f in s.fruits if f.start), None)
    if s.mode == "menu":
        draw_text(frame, "Finger Slice", W / 2, H * 0.17, int(min(W * 0.1, R * 2.4)), C.WHITE, align="center")
        if start:
            _start_ring(frame, start, s.t)
            _caption(frame, s, start, "Swipe the melon to start")
    if s.mode == "over":
        cw, ch = int(R * 7.5), int(R * 3.6)
        x0, y0 = int(W / 2 - cw / 2), int(H * 0.05)
        panel(frame, x0, y0, x0 + cw, y0 + ch, int(R * 0.6), C.INK, 0.6)
        title = "New best!" if s.new_best else "Game over"
        draw_text(frame, title, W / 2, y0 + R * 0.85, int(R * 0.85), C.GOLD if s.new_best else C.RED, align="center")
        draw_text(frame, str(s.score), W / 2, y0 + R * 2.0, int(R * 1.4), C.WHITE, align="center")
        draw_text(frame, f"BEST {s.best}", W / 2, y0 + R * 3.0, int(R * 0.4), C.MUTED, align="center")
        if start:
            _start_ring(frame, start, s.t)
            _caption(frame, s, start, "Swipe to play again")


def _caption(frame, s, f, label):
    R = s.R
    w = int(len(label) * R * 0.3 + R)
    y = int(f.y + f.r * 1.35 + R * 0.9)
    panel(frame, int(s.W / 2 - w / 2), y - int(R * 0.42), int(s.W / 2 + w / 2), y + int(R * 0.42), int(R * 0.42), C.INK, 0.55)
    draw_text(frame, label, s.W / 2, y, int(R * 0.45), C.WHITE, align="center")
