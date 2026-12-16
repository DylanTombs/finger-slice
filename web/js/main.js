import { createGame } from './game.js';
import { drawHand, drawGrid, drawFrame } from './hud.js';
import { FONTS } from './draw.js';

const HAND_HOLD_MS = 250; // keep drawing a hand briefly if tracking drops a frame
const $ = (id) => document.getElementById(id);
const cv = $('cv');
const ctx = cv.getContext('2d');
const video = $('video');
const game = createGame();

let W = 0, H = 0;
let detect = null;
let status = 'INITIALISING CAMERA';
let mouse = [];
let last = performance.now();
let hands = [];
let handsAt = 0;
const counters = { frames: 0, model: 0, since: performance.now(), fps: 0, hz: 0 };

function resize() {
  const dpr = window.devicePixelRatio || 1;
  W = window.innerWidth;
  H = window.innerHeight;
  cv.width = Math.round(W * dpr);
  cv.height = Math.round(H * dpr);
  cv.style.width = `${W}px`;
  cv.style.height = `${H}px`;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  game.resize(W, H);
}

function cover() {
  const vw = video.videoWidth || 1280;
  const vh = video.videoHeight || 720;
  const s = Math.max(W / vw, H / vh);
  return { s, vw, vh, dx: (W - vw * s) / 2, dy: (H - vh * s) / 2 };
}

// Video is drawn mirrored, so flip x to match what the player sees.
function toScreen(p, c) {
  return { x: W - (p.x * c.vw * c.s + c.dx), y: p.y * c.vh * c.s + c.dy, z: p.z };
}

function drawBackground() {
  ctx.fillStyle = '#02060c';
  ctx.fillRect(0, 0, W, H);
  if (!detect || video.readyState < 2) return;
  const c = cover();
  ctx.save();
  ctx.translate(W, 0);
  ctx.scale(-1, 1);
  ctx.filter = 'saturate(0.55) contrast(1.15) brightness(0.8)';
  ctx.drawImage(video, c.dx, c.dy, c.vw * c.s, c.vh * c.s);
  ctx.restore();
  ctx.fillStyle = 'rgba(0,18,36,.42)';
  ctx.fillRect(0, 0, W, H);
}

function tick(now) {
  counters.frames++;
  if (now - counters.since >= 1000) {
    counters.fps = counters.frames;
    counters.hz = counters.model;
    counters.frames = 0;
    counters.model = 0;
    counters.since = now;
  }
}

function trackHands(now) {
  const raw = detect ? detect(now) : null;
  if (!raw) return null;
  counters.model++;
  const c = cover();
  hands = raw.map((h) => ({ ...h, raw: h.lm, pts: h.lm.map((p) => toScreen(p, c)) }));
  handsAt = now;
  return hands.map((h) => h.pts[8]);
}

function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  tick(now);
  const tips = trackHands(now);
  const visible = now - handsAt < HAND_HOLD_MS ? hands : [];
  game.update(dt, now, tips, mouse);
  mouse = [];

  const t = now / 1000;
  const unit = Math.max(26, Math.min(W, H) * 0.065);
  drawBackground();
  drawGrid(ctx, W, H, t);
  game.render(ctx, now);
  visible.forEach((h) => drawHand(ctx, h, t, unit));
  drawFrame(ctx, W, H, t, { hands: visible.length, fps: counters.fps, hz: counters.hz });
  if (status) drawStatus(t);
  requestAnimationFrame(frame);
}

function drawStatus(t) {
  ctx.save();
  ctx.font = `500 14px ${FONTS.mono}`;
  ctx.textAlign = 'center';
  ctx.fillStyle = Math.sin(t * 5) > -0.3 ? '#33f0ff' : 'rgba(51,240,255,.3)';
  ctx.fillText(status, W / 2, H - 40);
  ctx.restore();
}

function cameraError(err) {
  console.error('[finger-slice] camera/hand tracking failed', err);
  const name = err && err.name;
  if (name === 'NotAllowedError') return 'CAMERA BLOCKED: ALLOW CAMERA ACCESS AND RELOAD (CMD+R)';
  if (name === 'NotFoundError') return 'NO CAMERA FOUND';
  if (name === 'NotReadableError') return 'CAMERA BUSY IN ANOTHER APP: CLOSE IT AND RELOAD';
  return `HAND TRACKING FAILED: ${String((err && err.message) || 'UNKNOWN ERROR').toUpperCase()}`;
}

async function startTracking() {
  try {
    const { startHands } = await import('./hands.js');
    detect = await startHands(video, (s) => { status = s; });
    status = '';
  } catch (err) {
    status = cameraError(err);
  }
}

// Mouse/touch drag still slices: handy for testing without a camera.
cv.addEventListener('pointermove', (e) => {
  if (e.buttons || e.pointerType === 'touch') mouse = [...mouse, { x: e.clientX, y: e.clientY, t: e.timeStamp }];
});

window.addEventListener('keydown', (e) => {
  if (e.key !== 'f' && e.key !== 'F') return;
  const req = document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
  req.catch((err) => console.warn('[finger-slice] fullscreen refused', err));
});

window.addEventListener('resize', resize);
resize();
startTracking();
Promise.all([document.fonts.load('800 40px Orbitron'), document.fonts.load('500 14px "JetBrains Mono"')])
  .catch((err) => console.warn('[finger-slice] fonts failed to load', err))
  .finally(() => requestAnimationFrame(frame));
