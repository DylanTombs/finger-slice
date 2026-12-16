"""Main loop: newest camera frame -> hand tracking -> game update -> render -> window."""
import time

import cv2
import numpy as np

from . import config as C
from .game import load_best, new_game, update
from .hud import draw_hand
from .render import draw_world
from .tracking import FrameGrabber, HandTracker, ensure_model
from .ui import draw_ui

QUIT_KEYS = {ord("q"), ord("Q"), 27}
INDEX_TIP = 8
CAMERA_HELP = ("Couldn't read the camera. On macOS: System Settings > Privacy & Security > Camera, "
               "turn on your terminal app, then run again.")


def _open_camera() -> cv2.VideoCapture:
    cap = cv2.VideoCapture(C.CAMERA_INDEX)
    if not cap.isOpened():
        raise SystemExit(CAMERA_HELP)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, C.CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, C.CAM_H)
    cap.set(cv2.CAP_PROP_FPS, 60)        # use 60 fps if the camera supports it
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # don't queue old frames
    return cap


def _compose(frame, state, hands, now) -> np.ndarray:
    out = frame.copy()
    draw_world(out, state, now)
    for h in hands:
        draw_hand(out, h)
    draw_ui(out, state)
    if state.flash > 0:
        out = cv2.addWeighted(out, 1 - state.flash, np.full_like(out, 255), state.flash, 0)
    return out


def _toggle_fullscreen() -> None:
    full = cv2.getWindowProperty(C.WINDOW, cv2.WND_PROP_FULLSCREEN) == cv2.WINDOW_FULLSCREEN
    cv2.setWindowProperty(C.WINDOW, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_NORMAL if full else cv2.WINDOW_FULLSCREEN)


def _loop(grabber: FrameGrabber, tracker: HandTracker) -> None:
    seq, raw = grabber.next(0)
    h, w = raw.shape[:2]
    state = new_game(w, h, load_best())
    t0 = last = time.perf_counter()
    while True:
        seq, raw = grabber.next(seq)
        frame = cv2.flip(raw, 1)
        now = time.perf_counter()
        dt, last = min(0.05, now - last), now

        rgb = np.ascontiguousarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        hands = tracker.detect(rgb, w, h, int((now - t0) * 1000))
        state = update(state, dt, now, [hd.pts[INDEX_TIP][:2] for hd in hands])
        cv2.imshow(C.WINDOW, _compose(frame, state, hands, now))

        key = cv2.waitKey(1) & 0xFF
        if key in QUIT_KEYS or cv2.getWindowProperty(C.WINDOW, cv2.WND_PROP_VISIBLE) < 1:
            return
        if key in (ord("f"), ord("F")):
            _toggle_fullscreen()


def run() -> None:
    ensure_model()
    tracker = HandTracker()
    cap = _open_camera()
    grabber = FrameGrabber(cap)
    try:
        cv2.namedWindow(C.WINDOW, cv2.WINDOW_NORMAL)
        cv2.setWindowProperty(C.WINDOW, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        print("Finger Slice running. Q / Esc to quit, F to toggle fullscreen.")
        _loop(grabber, tracker)
    except RuntimeError as err:
        raise SystemExit(f"{CAMERA_HELP} ({err})")
    finally:
        grabber.stop()
        cap.release()
        tracker.close()
        cv2.destroyAllWindows()
