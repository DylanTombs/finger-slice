# Finger Slice

A webcam fruit-slicing game controlled with your index finger, using MediaPipe hand tracking.

## Run

```
./slice
```

First run creates a Python 3.13 venv, installs `requirements.txt` and downloads the MediaPipe hand model (~8 MB).
macOS will ask for camera access for your terminal app.

- **Q / Esc**: quit
- **F**: toggle fullscreen

## How it works

- `fingerslice/tracking.py`: threaded camera grabber (newest frame only, for low latency) and the MediaPipe hand landmarker
- `fingerslice/game.py`: immutable game state: spawning, slicing, combos, lives, bombs
- `fingerslice/render.py`: fruit (system emoji), halves, juice stains, knife slash
- `fingerslice/ui.py`: score card, lives, menu and game-over screens
- `fingerslice/hud.py`: hand skeleton overlay

`web/` holds an earlier browser version.
