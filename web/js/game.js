// Game state + rules. State is replaced (not mutated) each step.
import { FRUITS, FONTS, drawFruit, drawHalf, drawBomb, drawSplat, drawParticle, drawBlade, drawText, drawCross } from './draw.js';
import { BLADE, updateBlades, segSpeed, segDist } from './blades.js';

const CFG = {
  gravity: 1.15, lives: 3, comboWindow: 320, comboMin: 3, minSpeed: 0.9,
  maxParts: 450, splatLife: 1.6, restartDelay: 1.4, bombsAfter: 6, bestKey: 'finger-slice-best',
};
const rand = (a, b) => a + Math.random() * (b - a);
let uid = 0;

function loadBest() {
  try { return Number(localStorage.getItem(CFG.bestKey)) || 0; } catch { return 0; }
}
function saveBest(v) {
  try { localStorage.setItem(CFG.bestKey, String(v)); } catch { /* storage unavailable: best resets next visit */ }
}

export function createGame({ onStart = () => {}, onOver = () => {} } = {}) {
  let W = 1, H = 1, R = 40;
  let st = fresh('menu', loadBest());

  function fresh(state, best) {
    return { state, t: 0, fruits: [], halves: [], parts: [], splats: [], texts: [], blades: [],
      score: 0, lives: CFG.lives, combo: 0, lastSlice: 0, comboPos: null, spawnAt: 0.8,
      shake: 0, flash: 0, overAt: 0, best };
  }

  const startFruit = () => ({ id: ++uid, start: true, type: 0, x: W / 2, y: H * 0.5, vx: 0, vy: 0, r: R * 1.9, rot: 0, vr: 0 });
  const text = (s, str, x, y, color, size) => [...s.texts, { str, x, y, color, size, age: 0, life: 1.1 }];

  function launch(s, bomb) {
    const type = Math.floor(Math.random() * FRUITS.length);
    const r = bomb ? R * 0.95 : R * FRUITS[type].size;
    const g = H * CFG.gravity;
    const x = W * rand(0.15, 0.85);
    const vy = -Math.sqrt(2 * g * H * rand(0.5, 0.82));
    const flight = (-vy / g) * 2;
    return { id: ++uid, bomb, type, r, x, y: H + r, vx: (W * rand(0.3, 0.7) - x) / flight, vy, rot: rand(0, 6), vr: rand(-3, 3) };
  }

  function maybeSpawn(s) {
    if (s.state !== 'play' || s.t < s.spawnAt) return s;
    const level = Math.min(5, 1 + s.t / 14);
    const count = 1 + Math.floor(Math.random() * level);
    const bombChance = s.t > CFG.bombsAfter ? Math.min(0.28, 0.08 + s.t / 220) : 0;
    const wave = Array.from({ length: count }, () => launch(s, Math.random() < bombChance));
    return { ...s, fruits: [...s.fruits, ...wave], spawnAt: s.t + Math.max(0.75, 1.7 - s.t / 50) };
  }

  function startGame(s) {
    onStart();
    return { ...fresh('play', s.best), splats: s.splats, parts: s.parts, halves: s.halves, blades: s.blades };
  }

  function gameOver(s) {
    const best = Math.max(s.best, s.score);
    if (best > s.best) saveBest(best);
    onOver(s.score);
    return { ...s, state: 'over', overAt: s.t, best, newBest: s.score > s.best && s.score > 0, combo: 0 };
  }

  function explode(s, f) {
    const parts = Array.from({ length: 50 }, () => {
      const a = rand(0, Math.PI * 2), v = rand(0.15, 0.7) * W;
      return { x: f.x, y: f.y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, rot: 0, vr: 0, age: 0, life: rand(0.4, 1.1), r: rand(3, 9), c: Math.random() > 0.5 ? '#ff8a1c' : '#ffe14d' };
    });
    return gameOver({ ...s, parts: [...s.parts, ...parts].slice(-CFG.maxParts), flash: 1, shake: R * 0.7 });
  }

  function sliceFruit(s, f, ang, now) {
    const juice = FRUITS[f.type].juice;
    const nx = -Math.sin(ang), ny = Math.cos(ang), push = W * 0.12;
    const halves = [1, -1].map((sg, i) => ({ id: ++uid, type: f.type, r: f.r, x: f.x, y: f.y,
      vx: f.vx + nx * push * sg, vy: f.vy * 0.5 + ny * push * sg, rot: ang + (i ? Math.PI : 0), inner: f.rot - ang - (i ? Math.PI : 0), vr: rand(-4, 4) }));
    const parts = Array.from({ length: 18 }, () => {
      const a = rand(0, Math.PI * 2), v = rand(0.08, 0.45) * W;
      return { x: f.x, y: f.y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - H * 0.15, rot: 0, vr: 0, age: 0, life: rand(0.4, 0.9), r: rand(2, 6) * R / 40, c: juice };
    });
    const splat = { x: f.x, y: f.y, r: f.r * 1.5, c: juice, age: 0, life: CFG.splatLife, seed: Math.random() };
    const playing = s.state === 'play';
    return { ...s,
      halves: [...s.halves, ...halves],
      parts: [...s.parts, ...parts].slice(-CFG.maxParts),
      splats: [...s.splats, splat].slice(-14),
      score: s.score + (playing ? 1 : 0),
      combo: playing ? s.combo + 1 : 0,
      lastSlice: now,
      comboPos: { x: f.x, y: f.y } };
  }

  function cutAlong(s, seg, now) {
    const ang = Math.atan2(seg.b.y - seg.a.y, seg.b.x - seg.a.x);
    const hit = s.fruits.filter((f) => (s.state === 'play' || f.start) && segDist(f.x, f.y, seg.a, seg.b) < f.r);
    if (!hit.length) return s;
    const ids = new Set(hit.map((f) => f.id));
    return hit.reduce((acc, f) => {
      if (f.start) return startGame({ ...acc, fruits: [] });
      if (acc.state !== 'play') return acc;
      return f.bomb ? explode(acc, f) : sliceFruit(acc, f, ang, now);
    }, { ...s, fruits: s.fruits.filter((f) => !ids.has(f.id)) });
  }

  function applyBlades(s, now, hands, mouse) {
    const blades = updateBlades(s.blades, now, hands, mouse, W);
    const segs = blades.flatMap((b) => b.segs);
    return segs.reduce((acc, seg) => {
      const speed = segSpeed(seg, W);
      if (speed < CFG.minSpeed) return acc;
      return cutAlong(acc, seg, now);
    }, { ...s, blades });
  }

  function physics(s, dt) {
    const g = H * CFG.gravity;
    const move = (o) => ({ ...o, x: o.x + o.vx * dt, y: o.y + o.vy * dt, vy: o.vy + g * dt, rot: o.rot + o.vr * dt });
    const age = (o) => ({ ...o, age: o.age + dt });
    return { ...s,
      fruits: s.fruits.map((f) => (f.start ? { ...f, x: W / 2, y: H * 0.5 + Math.sin(s.t * 2.2) * R * 0.3, rot: f.rot + dt * 0.5 } : move(f))),
      halves: s.halves.map(move).filter((h) => h.y < H + h.r * 3),
      parts: s.parts.map((p) => age(move(p))).filter((p) => p.age < p.life),
      splats: s.splats.map(age).filter((p) => p.age < p.life),
      texts: s.texts.map((x) => ({ ...age(x), y: x.y - 50 * dt })).filter((x) => x.age < x.life),
      shake: s.shake * 0.88,
      flash: Math.max(0, s.flash - dt * 2.5) };
  }

  function checkMisses(s) {
    const gone = s.fruits.filter((f) => !f.start && f.vy > 0 && f.y > H + f.r * 2);
    if (!gone.length) return s;
    const missed = s.state === 'play' ? gone.filter((f) => !f.bomb) : [];
    const kept = s.fruits.filter((f) => !gone.includes(f));
    if (!missed.length) return { ...s, fruits: kept };
    const texts = missed.reduce((tx, f) => [...tx, { str: '✕', x: Math.min(W - R, Math.max(R, f.x)), y: H - R * 1.2, color: '#ff3d9a', size: R * 1.1, age: 0, life: 0.9 }], s.texts);
    const next = { ...s, fruits: kept, texts, lives: s.lives - missed.length, shake: R * 0.25 };
    return next.lives <= 0 ? gameOver({ ...next, lives: 0 }) : next;
  }

  function maybeCombo(s, now) {
    if (!s.combo || now - s.lastSlice < CFG.comboWindow) return s;
    if (s.combo < CFG.comboMin || s.state !== 'play') return { ...s, combo: 0 };
    const p = s.comboPos;
    return { ...s, combo: 0, score: s.score + s.combo, texts: text(s, `COMBO x${s.combo}  +${s.combo}`, p.x, p.y - R, '#33f0ff', R * 0.7) };
  }

  function maybeRestartFruit(s) {
    const needs = s.state === 'menu' || (s.state === 'over' && s.t - s.overAt > CFG.restartDelay);
    if (!needs || s.fruits.some((f) => f.start)) return s;
    return { ...s, fruits: [...s.fruits, startFruit()] };
  }

  function update(dt, now, hands, mouse) {
    const steps = [
      (s) => ({ ...s, t: s.t + dt }),
      (s) => applyBlades(s, now, hands, mouse),
      (s) => physics(s, dt),
      checkMisses,
      (s) => maybeCombo(s, now),
      maybeSpawn,
      maybeRestartFruit,
    ];
    st = steps.reduce((s, step) => step(s), st);
  }

  function renderHud(ctx) {
    const s = st;
    if (s.state === 'play') {
      drawText(ctx, 'SCORE', 48, 52, 12, '#33f0ff', { align: 'left', font: FONTS.mono, glow: false });
      drawText(ctx, String(s.score).padStart(3, '0'), 46, 52 + R * 0.75, R * 1.1, '#ffffff', { align: 'left' });
      drawText(ctx, `BEST ${s.best}`, 48, 52 + R * 1.5, 12, '#33f0ff', { align: 'left', font: FONTS.mono, glow: false });
      for (let i = 0; i < CFG.lives; i++) {
        drawCross(ctx, W - 60 - i * R * 1.0, 60, R * 0.3, i < CFG.lives - s.lives ? '#ff3d9a' : 'rgba(255,255,255,.3)');
      }
    }
    const fruit = s.fruits.find((f) => f.start);
    if (s.state === 'menu') drawText(ctx, 'FINGER SLICE', W / 2, H * 0.2, Math.min(W * 0.075, R * 1.6), '#33f0ff');
    if (s.state === 'over') {
      drawText(ctx, s.newBest ? 'NEW BEST' : 'GAME OVER', W / 2, H * 0.16, Math.min(W * 0.07, R * 1.5), s.newBest ? '#33f0ff' : '#ff3d9a');
      drawText(ctx, String(s.score), W / 2, H * 0.29, R * 1.3, '#ffffff');
    }
    if (fruit) drawText(ctx, s.state === 'menu' ? 'SLICE TO START' : 'SLICE TO GO AGAIN', W / 2, fruit.y + fruit.r + R * 0.8, 15, '#ffffff', { font: FONTS.mono, glow: false });
  }

  function render(ctx, now) {
    const s = st;
    ctx.save();
    if (s.shake > 0.5) ctx.translate(rand(-1, 1) * s.shake, rand(-1, 1) * s.shake);
    s.splats.forEach((p) => drawSplat(ctx, p));
    s.halves.forEach((h) => drawHalf(ctx, h));
    s.fruits.forEach((f) => (f.bomb ? drawBomb(ctx, f, s.t) : drawFruit(ctx, f)));
    s.parts.forEach((p) => drawParticle(ctx, p));
    s.blades.forEach((b) => drawBlade(ctx, b, now, BLADE.trailMs, R * 0.32));
    s.texts.forEach((x) => drawText(ctx, x.str, x.x, x.y, x.size, x.color, { alpha: 1 - x.age / x.life }));
    ctx.restore();
    renderHud(ctx);
    if (s.flash > 0) {
      ctx.fillStyle = `rgba(255,255,255,${s.flash})`;
      ctx.fillRect(0, 0, W, H);
    }
  }

  function resize(w, h) {
    W = w; H = h; R = Math.max(26, Math.min(w, h) * 0.065);
    st = { ...st, fruits: st.fruits.map((f) => (f.start ? { ...f, r: R * 1.9 } : f)) };
  }

  return { update, render, resize };
}
