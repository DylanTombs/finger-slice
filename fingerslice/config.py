"""Constants for Finger Slice. Colours are BGR (OpenCV order)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "hand_landmarker.task"
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
             "hand_landmarker/float16/1/hand_landmarker.task")
BEST_PATH = ROOT / ".best"

WINDOW = "Finger Slice"
CAMERA_INDEX = 0
CAM_W, CAM_H = 1280, 720

# Physics + rules (screen-relative units)
GRAVITY = 1.15          # screen heights / s^2
LIVES = 3
COMBO_WINDOW = 0.32     # s between slices to keep a combo going
COMBO_MIN = 3
MIN_SPEED = 0.45        # swipe speed needed to cut, screen widths / s
TRAIL_S = 0.12          # how long the knife slash lingers
BLADE_TTL = 0.3         # keep a blade alive across a dropped tracking frame
SMOOTHING = 0.9         # 1.0 = raw fingertip (no lag)
HIT_SLACK = 1.25        # fruit hit radius multiplier, forgiving cuts
MATCH_DIST = 0.3        # max jump (screen widths) to treat a tip as the same blade
RESTART_DELAY = 1.4
BOMBS_AFTER = 6.0
MAX_PARTICLES = 400
SPLAT_LIFE = 3.0       # juice stains stick around, then fade
FLASH_LIFE = 0.14      # bright cut line across a sliced fruit


def bgr(hex_rgb: str) -> tuple:
    h = hex_rgb.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (b, g, r)


CYAN = bgr("#33f0ff")
PINK = bgr("#ff3d9a")
GOLD = bgr("#ffd23f")
RED = bgr("#ff3b30")
SLASH_EDGE = bgr("#b9c6d6")  # cool steel edge around the white slash
INK = (28, 22, 18)
MUTED = bgr("#c9ced6")
WHITE = (255, 255, 255)
DIM = (150, 150, 150)
BOMB_RED = bgr("#ff1e3c")
FIRE = (bgr("#ff8a1c"), bgr("#ffe14d"))

# (emoji, juice colour, size multiplier)
FRUITS = [
    ("🍉", bgr("#ff3b4f"), 1.35),
    ("🍊", bgr("#ffa62b"), 1.0),
    ("🍎", bgr("#fff1c9"), 1.0),
    ("🍋", bgr("#fff176"), 0.95),
    ("🥝", bgr("#9be15d"), 0.9),
    ("🍑", bgr("#ffb38a"), 1.0),
    ("🍍", bgr("#ffe066"), 1.25),
    ("🥭", bgr("#ffb627"), 1.0),
    ("🍐", bgr("#e8f5a3"), 1.0),
    ("🍓", bgr("#ff2d55"), 0.85),
]
BOMB = "💣"

EMOJI_FONT = "/System/Library/Fonts/Apple Color Emoji.ttc"
EMOJI_PX = 160  # Apple Color Emoji only renders at its bitmap size
FONT_PATHS = {
    "mono": ["/System/Library/Fonts/SFNSMono.ttf", "/System/Library/Fonts/Menlo.ttc"],
    "title": ["/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
              "/System/Library/Fonts/Supplemental/Impact.ttf"],
}
