"""Game state and rules. Every step returns a new State (frozen dataclasses)."""
import itertools
import math
import random
from dataclasses import dataclass, field, replace

from . import config as C
from .sprites import halves as cut_sprite

_ids = itertools.count(1)
U = random.uniform


@dataclass(frozen=True)
class Fruit:
    id: int
    kind: int
    x: float
    y: float
    vx: float
    vy: float
    r: float
    rot: float
    vr: float
    bomb: bool = False
    start: bool = False


@dataclass(frozen=True, eq=False)
class Half:
    x: float
    y: float
    vx: float
    vy: float
    r: float
    rot: float
    vr: float
    img: object


@dataclass(frozen=True)
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    r: float
    color: tuple
    life: float
    age: float = 0.0


@dataclass(frozen=True)
class Splat:
    x: float
    y: float
    r: float
    color: tuple
    seed: float
    ang: float = 0.0
    age: float = 0.0


@dataclass(frozen=True)
class CutFlash:
    x: float
    y: float
    r: float
    ang: float
    age: float = 0.0


@dataclass(frozen=True)
class Popup:
    text: str
    x: float
    y: float
    color: tuple
    size: int
    age: float = 0.0
    life: float = 1.1


@dataclass(frozen=True)
class Blade:
    pts: tuple   # (x, y, t)
    seen: float


@dataclass(frozen=True)
class State:
    W: int
    H: int
    R: float
    best: int
    mode: str = "menu"
    t: float = 0.0
    fruits: tuple = ()
    halves: tuple = ()
    parts: tuple = ()
    splats: tuple = ()
    flashes: tuple = ()
    popups: tuple = ()
    blades: tuple = ()          # ((side, Blade), ...)
    score: int = 0
    lives: int = C.LIVES
    combo: int = 0
    last_slice: float = 0.0
    combo_pos: tuple = (0.0, 0.0)
    spawn_at: float = 0.8
    shake: float = 0.0
    flash: float = 0.0
    over_at: float = 0.0
    new_best: bool = False


def load_best() -> int:
    try:
        return int(C.BEST_PATH.read_text().strip() or 0)
    except (OSError, ValueError):
        return 0


def save_best(v: int) -> None:
    try:
        C.BEST_PATH.write_text(str(v))
    except OSError as err:
        print(f"[finger-slice] couldn't save best score: {err}")


def new_game(W: int, H: int, best: int) -> State:
    s = State(W=W, H=H, R=max(26.0, min(W, H) * 0.065), best=best)
    return replace(s, fruits=(start_fruit(s),))


def start_fruit(s: State) -> Fruit:
    return Fruit(next(_ids), 0, s.W / 2, s.H * 0.5, 0, 0, s.R * 1.9, 0, 0, start=True)


def _launch(s: State, bomb: bool) -> Fruit:
    kind = random.randrange(len(C.FRUITS))
    r = s.R * (0.95 if bomb else C.FRUITS[kind][2])
    g = s.H * C.GRAVITY
    x = s.W * U(0.15, 0.85)
    vy = -math.sqrt(2 * g * s.H * U(0.5, 0.82))
    flight = (-vy / g) * 2
    return Fruit(next(_ids), kind, x, s.H + r, (s.W * U(0.3, 0.7) - x) / flight, vy, r, U(0, 6), U(-3, 3), bomb=bomb)


def _spawn(s: State) -> State:
    if s.mode != "play" or s.t < s.spawn_at:
        return s
    level = min(5.0, 1 + s.t / 14)
    count = 1 + int(random.random() * level)
    bomb_p = min(0.28, 0.08 + s.t / 220) if s.t > C.BOMBS_AFTER else 0.0
    wave = tuple(_launch(s, random.random() < bomb_p) for _ in range(count))
    return replace(s, fruits=s.fruits + wave, spawn_at=s.t + max(0.75, 1.7 - s.t / 50))


def _game_over(s: State) -> State:
    best = max(s.best, s.score)
    if best > s.best:
        save_best(best)
    return replace(s, mode="over", over_at=s.t, best=best, combo=0, new_best=s.score > s.best and s.score > 0)


def _burst(x, y, n, colors, speed, life, size, lift=0.0, W=1.0, H=1.0):
    def one():
        a, v = U(0, math.tau), U(*speed) * W
        return Particle(x, y, math.cos(a) * v, math.sin(a) * v - H * lift, U(*size), random.choice(colors), U(*life))
    return tuple(one() for _ in range(n))


def _explode(s: State, f: Fruit) -> State:
    parts = _burst(f.x, f.y, 50, C.FIRE, (0.15, 0.7), (0.4, 1.1), (3, 9), W=s.W, H=s.H)
    return _game_over(replace(s, parts=(s.parts + parts)[-C.MAX_PARTICLES:], flash=1.0, shake=s.R * 0.7))


def _spray(f: Fruit, ang: float, juice: tuple, s: State) -> tuple:
    """Juice flung mostly along the cut direction (both ways), plus a few stray drops."""
    k = s.R / 40

    def drop(along: bool):
        a = ang + (0 if random.random() < 0.6 else math.pi) + U(-0.5, 0.5) if along else U(0, math.tau)
        v = U(0.25, 0.7) * s.W if along else U(0.05, 0.3) * s.W
        return Particle(f.x, f.y, math.cos(a) * v, math.sin(a) * v - s.H * 0.1, U(2, 5) * k, juice, U(0.3, 0.7))

    return tuple(drop(i < 22) for i in range(30))


def _slice(s: State, f: Fruit, ang: float, now: float) -> State:
    ch, juice, _ = C.FRUITS[f.kind]
    top, bottom = cut_sprite(ch, int(f.r), f.rot - ang, juice)
    nx, ny, push = -math.sin(ang), math.cos(ang), s.W * 0.12
    new_halves = (
        Half(f.x, f.y, f.vx - nx * push, f.vy * 0.5 - ny * push, f.r, ang, U(-4, 4), top),
        Half(f.x, f.y, f.vx + nx * push, f.vy * 0.5 + ny * push, f.r, ang, U(-4, 4), bottom),
    )
    parts = _spray(f, ang, juice, s)
    playing = s.mode == "play"
    return replace(
        s,
        halves=s.halves + new_halves,
        parts=(s.parts + parts)[-C.MAX_PARTICLES:],
        splats=(s.splats + (Splat(f.x, f.y, f.r * 1.5, juice, random.random(), ang),))[-14:],
        flashes=s.flashes + (CutFlash(f.x, f.y, f.r, ang),),
        score=s.score + (1 if playing else 0),
        combo=s.combo + 1 if playing else 0,
        last_slice=now,
        combo_pos=(f.x, f.y),
    )


def _seg_dist(px, py, a, b) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = dx * dx + dy * dy
    t = 0.0 if ln == 0 else max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / ln))
    return math.hypot(px - (a[0] + t * dx), py - (a[1] + t * dy))


def _cut(s: State, a, b, now: float) -> State:
    hits = [f for f in s.fruits if (s.mode == "play" or f.start) and _seg_dist(f.x, f.y, a, b) < f.r * C.HIT_SLACK]
    if not hits:
        return s
    ids = {f.id for f in hits}
    s = replace(s, fruits=tuple(f for f in s.fruits if f.id not in ids))
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    for f in hits:
        if f.start:
            s = _slice(s, f, ang, now)
            return replace(new_game(s.W, s.H, s.best), mode="play", fruits=(), halves=s.halves,
                           parts=s.parts, splats=s.splats, blades=s.blades)
        if s.mode == "play":
            s = _explode(s, f) if f.bomb else _slice(s, f, ang, now)
    return s


def _match(blades: dict, tips: list, W: int) -> list:
    """Pair each fingertip with the nearest live blade (labels can flip between frames)."""
    free, pairs = dict(blades), []
    for x, y in tips:
        best = min(free, key=lambda k: math.dist(free[k].pts[-1][:2], (x, y)), default=None)
        if best is not None and math.dist(free[best].pts[-1][:2], (x, y)) < W * C.MATCH_DIST:
            pairs.append((best, (x, y)))
            free.pop(best)
        else:
            pairs.append((next(_ids), (x, y)))
    return pairs


def _blades(s: State, now: float, tips: list) -> State:
    blades = {k: b for k, b in s.blades if now - b.seen < C.BLADE_TTL}
    segs = []
    for side, (x, y) in _match(blades, tips, s.W):
        old = blades.get(side)
        prev = old.pts[-1] if old and old.pts else None
        if prev:
            x, y = prev[0] + (x - prev[0]) * C.SMOOTHING, prev[1] + (y - prev[1]) * C.SMOOTHING
        pt = (x, y, now)
        kept = tuple(p for p in (old.pts if old else ()) if now - p[2] < C.TRAIL_S)
        blades = {**blades, side: Blade(kept + (pt,), now)}
        if prev:
            segs.append((prev, pt))
    s = replace(s, blades=tuple(blades.items()))
    for a, b in segs:
        speed = math.hypot(b[0] - a[0], b[1] - a[1]) / max(b[2] - a[2], 1e-3) / s.W
        if speed >= C.MIN_SPEED:
            s = _cut(s, a, b, now)
    return s


def _physics(s: State, dt: float) -> State:
    g = s.H * C.GRAVITY

    def move(o):
        return replace(o, x=o.x + o.vx * dt, y=o.y + o.vy * dt, vy=o.vy + g * dt)

    def fruit(f):
        if f.start:
            return replace(f, x=s.W / 2, y=s.H * 0.5 + math.sin(s.t * 2.2) * s.R * 0.3, rot=f.rot + dt * 0.5)
        return replace(move(f), rot=f.rot + f.vr * dt)

    return replace(
        s,
        fruits=tuple(fruit(f) for f in s.fruits),
        halves=tuple(h for h in (replace(move(h), rot=h.rot + h.vr * dt) for h in s.halves) if h.y < s.H + h.r * 3),
        parts=tuple(p for p in (replace(move(p), age=p.age + dt) for p in s.parts) if p.age < p.life),
        splats=tuple(p for p in (replace(p, age=p.age + dt) for p in s.splats) if p.age < C.SPLAT_LIFE),
        flashes=tuple(p for p in (replace(p, age=p.age + dt) for p in s.flashes) if p.age < C.FLASH_LIFE),
        popups=tuple(p for p in (replace(p, age=p.age + dt, y=p.y - 50 * dt) for p in s.popups) if p.age < p.life),
        shake=s.shake * 0.88,
        flash=max(0.0, s.flash - dt * 2.5),
    )


def _misses(s: State) -> State:
    gone = [f for f in s.fruits if not f.start and f.vy > 0 and f.y > s.H + f.r * 2]
    if not gone:
        return s
    gone_ids = {f.id for f in gone}
    kept = tuple(f for f in s.fruits if f.id not in gone_ids)
    missed = [f for f in gone if not f.bomb] if s.mode == "play" else []
    if not missed:
        return replace(s, fruits=kept)
    pops = tuple(Popup("Miss!", min(s.W - s.R * 1.5, max(s.R * 1.5, f.x)), s.H - s.R * 1.2, C.RED, int(s.R * 0.7)) for f in missed)
    s = replace(s, fruits=kept, popups=s.popups + pops, lives=max(0, s.lives - len(missed)), shake=s.R * 0.25)
    return _game_over(s) if s.lives <= 0 else s


def _combo(s: State, now: float) -> State:
    if not s.combo or now - s.last_slice < C.COMBO_WINDOW:
        return s
    if s.combo < C.COMBO_MIN or s.mode != "play":
        return replace(s, combo=0)
    x, y = s.combo_pos
    pop = Popup(f"{s.combo} fruit combo! +{s.combo}", min(s.W - s.R * 4, max(s.R * 4, x)), max(s.R * 3, y - s.R), C.GOLD, int(s.R * 0.8), life=1.3)
    return replace(s, combo=0, score=s.score + s.combo, popups=s.popups + (pop,))


def _restart_fruit(s: State) -> State:
    needs = s.mode == "menu" or (s.mode == "over" and s.t - s.over_at > C.RESTART_DELAY)
    if not needs or any(f.start for f in s.fruits):
        return s
    return replace(s, fruits=s.fruits + (start_fruit(s),))


def update(s: State, dt: float, now: float, tips: list) -> State:
    s = replace(s, t=s.t + dt)
    s = _blades(s, now, tips)
    s = _physics(s, dt)
    s = _misses(s)
    s = _combo(s, now)
    s = _spawn(s)
    return _restart_fruit(s)
