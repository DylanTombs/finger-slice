"""MediaPipe hand tracking on (already mirrored) webcam frames."""
import threading
import time
import urllib.request
from dataclasses import dataclass

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

from . import config as C


@dataclass(frozen=True)
class Hand:
    side: str          # "Left" / "Right" as the player sees it
    score: float
    pts: tuple         # 21 (x_px, y_px, z) landmarks
    norm: tuple        # 21 (x, y, z) normalised landmarks


def ensure_model() -> None:
    if C.MODEL_PATH.exists():
        return
    C.MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = C.MODEL_PATH.with_suffix(".part")
    print("Downloading MediaPipe hand model (~8 MB, first run only)…")
    try:
        urllib.request.urlretrieve(C.MODEL_URL, tmp)
        tmp.rename(C.MODEL_PATH)
    except Exception as err:  # network, disk, HTTP errors
        tmp.unlink(missing_ok=True)
        raise SystemExit(f"Couldn't download the hand model ({err}). Check your connection and retry.")


class HandTracker:
    def __init__(self) -> None:
        options = vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(C.MODEL_PATH)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=2,
            min_hand_detection_confidence=0.4,
            min_hand_presence_confidence=0.4,
            min_tracking_confidence=0.4,
        )
        self._lm = vision.HandLandmarker.create_from_options(options)
        self._last_ts = -1

    def detect(self, rgb, w: int, h: int, ts_ms: int) -> list:
        ts = max(ts_ms, self._last_ts + 1)  # MediaPipe needs strictly increasing timestamps
        self._last_ts = ts
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        res = self._lm.detect_for_video(image, ts)
        hands = []
        for i, lms in enumerate(res.hand_landmarks):
            cat = res.handedness[i][0] if i < len(res.handedness) and res.handedness[i] else None
            norm = tuple((p.x, p.y, p.z) for p in lms)
            hands.append(Hand(
                side=cat.category_name if cat else f"Hand{i}",
                score=cat.score if cat else 0.0,
                pts=tuple((x * w, y * h, z) for x, y, z in norm),
                norm=norm,
            ))
        return hands

    def close(self) -> None:
        self._lm.close()


class FrameGrabber:
    """Reads the camera on a background thread and keeps only the newest frame,
    so the game never processes stale, buffered frames (the main source of lag)."""

    def __init__(self, cap: cv2.VideoCapture) -> None:
        self._cap = cap
        self._cond = threading.Condition()
        self._frame, self._seq, self._error, self._running = None, 0, None, True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        misses = 0
        while self._running:
            ok, frame = self._cap.read()
            if not ok or frame is None:
                misses += 1
                if misses > 60:
                    with self._cond:
                        self._error = "camera stopped sending frames"
                        self._cond.notify_all()
                    return
                time.sleep(0.01)
                continue
            misses = 0
            with self._cond:
                self._frame, self._seq = frame, self._seq + 1
                self._cond.notify_all()

    def next(self, last_seq: int, timeout: float = 2.0):
        """Block until a frame newer than last_seq arrives; returns (seq, frame)."""
        with self._cond:
            self._cond.wait_for(lambda: self._seq > last_seq or self._error, timeout=timeout)
            if self._error:
                raise RuntimeError(self._error)
            if self._seq <= last_seq:
                raise RuntimeError("timed out waiting for the camera")
            return self._seq, self._frame

    def stop(self) -> None:
        self._running = False
        self._thread.join(timeout=1.0)
