"""Clean hand skeleton overlay."""
import cv2

from . import config as C

AA = cv2.LINE_AA
BONES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11), (11, 12),
         (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17)]
INDEX_TIP = 8


def draw_hand(frame, hand) -> None:
    """White skeleton with a dark outline so it reads on any background."""
    ip = [(int(x), int(y)) for x, y, _ in hand.pts]
    for colour, width in ((C.INK, 4), (C.WHITE, 2)):
        for a, b in BONES:
            cv2.line(frame, ip[a], ip[b], colour, width, AA)
    for i, p in enumerate(ip):
        r = 6 if i == INDEX_TIP else 3
        cv2.circle(frame, p, r + 2, C.INK, -1, AA)
        cv2.circle(frame, p, r, C.WHITE, -1, AA)
