"""Draws the game world: juice stains, fruit, halves, spray, cut flashes and knife slashes."""
import math
import random

import cv2
import numpy as np

from . import config as C
from .sprites import blit, emoji, rotated

AA = cv2.LINE_AA


def _pt(x, y, off):
    return int(x + off[0]), int(y + off[1])


def _splat(frame, sp, off):
    """Juice stain stretched along the cut, flung droplets, and drips that run down."""
    fade = 0.8 * min(1.0, C.SPLAT_LIFE - sp.age)  # solid, then fades over the last second
    if fade <= 0.01:
        return
    rng = random.Random(sp.seed)
    pad = int(sp.r * 2.6)
    cx, cy = _pt(sp.x, sp.y, off)
    x0, y0 = max(cx - pad, 0), max(cy - pad, 0)
    x1, y1 = min(cx + pad, frame.shape[1]), min(cy + pad, frame.shape[0])
    if x0 >= x1 or y0 >= y1:
        return
    roi = frame[y0:y1, x0:x1]
    paint = roi.copy()
    c = (cx - x0, cy - y0)
    ca, sa = math.cos(sp.ang), math.sin(sp.ang)

    def at(t, n):
        return int(c[0] + (ca * t - sa * n) * sp.r), int(c[1] + (sa * t + ca * n) * sp.r)

    cv2.ellipse(paint, c, (int(sp.r * 0.8), int(sp.r * 0.42)), math.degrees(sp.ang), 0, 360, sp.color, -1, AA)
    for _ in range(7):  # lumpy body along the cut line
        cv2.circle(paint, at(rng.uniform(-0.9, 0.9), rng.uniform(-0.3, 0.3)), int(sp.r * rng.uniform(0.15, 0.32)), sp.color, -1, AA)
    for _ in range(12):  # droplets flung along the slice
        p = at(rng.choice((-1, 1)) * rng.uniform(1.0, 2.2), rng.uniform(-0.45, 0.45))
        cv2.circle(paint, p, max(1, int(sp.r * rng.uniform(0.04, 0.12))), sp.color, -1, AA)
    for _ in range(rng.randint(2, 4)):  # drips sliding down over time
        dx = int(rng.uniform(-0.5, 0.5) * sp.r)
        length = min(rng.uniform(0.4, 1.3) * sp.r, sp.age * rng.uniform(0.3, 0.7) * sp.r)
        th = max(2, int(sp.r * rng.uniform(0.04, 0.07)))
        bottom = (c[0] + dx, int(c[1] + length))
        cv2.line(paint, (c[0] + dx, c[1]), bottom, sp.color, th, AA)
        cv2.circle(paint, bottom, int(th * 0.9), sp.color, -1, AA)
    cv2.addWeighted(paint, fade, roi, 1 - fade, 0, dst=roi)


def _chaikin(pts, rounds=2):
    """Corner-cutting smoothing so a few camera samples become a smooth arc."""
    for _ in range(rounds):
        if len(pts) < 3:
            return pts
        out = [pts[0]]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            out += [(0.75 * ax + 0.25 * bx, 0.75 * ay + 0.25 * by), (0.25 * ax + 0.75 * bx, 0.25 * ay + 0.75 * by)]
        pts = out + [pts[-1]]
    return pts


def _slash_poly(pts, half_width):
    """Knife outline: needle-thin tail, widest just behind the tip, sharp point at the finger."""
    d = np.gradient(pts, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], axis=1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-6
    k = np.linspace(0, 1, len(pts))
    w = half_width * np.sin(np.pi * k ** 0.45) ** 1.2
    left, right = pts + nrm * w[:, None], pts - nrm * w[:, None]
    return np.concatenate([left, right[::-1]]).astype(np.int32)


def _blade(frame, blade, now, width, off):
    raw = [(p[0] + off[0], p[1] + off[1]) for p in blade.pts if now - p[2] < C.TRAIL_S]
    if len(raw) < 2 or math.dist(raw[0], raw[-1]) < width * 2:
        return  # no slash when the finger is still
    pts = np.array(_chaikin(raw), dtype=np.float64)
    cv2.fillPoly(frame, [_slash_poly(pts, width * 0.75)], C.SLASH_EDGE, AA)
    cv2.fillPoly(frame, [_slash_poly(pts, width * 0.5)], C.WHITE, AA)


def _flash(frame, fl, off):
    a = 1 - fl.age / C.FLASH_LIFE
    cx, cy = _pt(fl.x, fl.y, off)
    dx, dy = math.cos(fl.ang) * fl.r * 1.5, math.sin(fl.ang) * fl.r * 1.5
    cv2.line(frame, (int(cx - dx), int(cy - dy)), (int(cx + dx), int(cy + dy)), C.WHITE, max(1, int(fl.r * 0.1 * a)), AA)


def _bomb(frame, f, t, off):
    cx, cy = _pt(f.x, f.y, off)
    pulse = 0.5 + 0.5 * math.sin(t * 12)
    cv2.circle(frame, (cx, cy), int(f.r * (1.15 + 0.1 * pulse)), C.BOMB_RED, 3, AA)
    blit(frame, rotated(emoji(C.BOMB, int(f.r)), f.rot * 0.3), cx, cy)


def draw_world(frame, s, now) -> None:
    off = (random.uniform(-1, 1) * s.shake, random.uniform(-1, 1) * s.shake) if s.shake > 0.5 else (0, 0)
    for sp in s.splats:
        _splat(frame, sp, off)
    for h in s.halves:
        blit(frame, rotated(h.img, h.rot), *_pt(h.x, h.y, off))
    for f in s.fruits:
        if f.bomb:
            _bomb(frame, f, s.t, off)
        else:
            blit(frame, rotated(emoji(C.FRUITS[f.kind][0], int(f.r)), f.rot), *_pt(f.x, f.y, off))
    for p in s.parts:  # juice drops drawn as short streaks along their motion
        r = max(1, int(p.r * (1 - p.age / p.life)))
        head = _pt(p.x, p.y, off)
        cv2.line(frame, _pt(p.x - p.vx * 0.025, p.y - p.vy * 0.025, off), head, p.color, r, AA)
        cv2.circle(frame, head, max(1, int(r * 0.7)), p.color, -1, AA)
    for fl in s.flashes:
        _flash(frame, fl, off)
    for _, b in s.blades:
        _blade(frame, b, now, s.R * 0.3, off)
