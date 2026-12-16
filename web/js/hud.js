// High-tech overlay: hand skeletons, reticles, readouts, grid and scanline.
import { FONTS } from './draw.js';

const CYAN = '#33f0ff';
const PINK = '#ff3d9a';
const BONES = [[0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8], [5, 9], [9, 10], [10, 11], [11, 12],
  [9, 13], [13, 14], [14, 15], [15, 16], [13, 17], [17, 18], [18, 19], [19, 20], [0, 17]];
const TIPS = new Set([4, 8, 12, 16, 20]);
const INDEX_TIP = 8;
const PALM = [0, 5, 9, 13, 17];
const GRID = 64;

function mono(ctx, text, x, y, size, color, align = 'left') {
  ctx.font = `500 ${size}px ${FONTS.mono}`;
  ctx.textAlign = align;
  ctx.textBaseline = 'middle';
  ctx.fillStyle = color;
  ctx.fillText(text, x, y);
}

function brackets(ctx, x0, y0, x1, y1, len) {
  ctx.beginPath();
  [[x0, y0, 1, 1], [x1, y0, -1, 1], [x0, y1, 1, -1], [x1, y1, -1, -1]].forEach(([x, y, sx, sy]) => {
    ctx.moveTo(x + sx * len, y);
    ctx.lineTo(x, y);
    ctx.lineTo(x, y + sy * len);
  });
  ctx.stroke();
}

function reticle(ctx, p, r, t) {
  ctx.save();
  ctx.translate(p.x, p.y);
  ctx.strokeStyle = PINK;
  ctx.shadowColor = PINK;
  ctx.shadowBlur = 14;
  ctx.lineWidth = 2;
  ctx.rotate(t * 2.5);
  for (let i = 0; i < 4; i++) {
    ctx.beginPath();
    ctx.arc(0, 0, r, i * Math.PI / 2 + 0.25, i * Math.PI / 2 + Math.PI / 2 - 0.25);
    ctx.stroke();
  }
  ctx.rotate(-t * 5);
  ctx.setLineDash([3, 5]);
  ctx.beginPath();
  ctx.arc(0, 0, r * 1.55, 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();
}

function palmRing(ctx, pts, t, scale) {
  const c = PALM.reduce((a, i) => ({ x: a.x + pts[i].x / PALM.length, y: a.y + pts[i].y / PALM.length }), { x: 0, y: 0 });
  ctx.save();
  ctx.translate(c.x, c.y);
  ctx.rotate(-t);
  ctx.strokeStyle = 'rgba(51,240,255,.55)';
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  for (let i = 0; i <= 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    ctx[i ? 'lineTo' : 'moveTo'](Math.cos(a) * scale, Math.sin(a) * scale);
  }
  ctx.stroke();
  ctx.restore();
}

export function drawHand(ctx, hand, t, unit) {
  const pts = hand.pts;
  const xs = pts.map((p) => p.x);
  const ys = pts.map((p) => p.y);
  const pad = unit * 0.5;
  const box = [Math.min(...xs) - pad, Math.min(...ys) - pad, Math.max(...xs) + pad, Math.max(...ys) + pad];

  ctx.save();
  ctx.lineCap = 'round';
  // bounding brackets + label
  ctx.strokeStyle = 'rgba(51,240,255,.8)';
  ctx.lineWidth = 2;
  brackets(ctx, ...box, unit * 0.45);
  mono(ctx, `${hand.side.toUpperCase()}_HAND  CONF ${(hand.score * 100).toFixed(1)}%`, box[0], box[3] + 14, 12, CYAN);

  // bones
  ctx.strokeStyle = CYAN;
  ctx.shadowColor = CYAN;
  ctx.shadowBlur = 12;
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  BONES.forEach(([a, b]) => { ctx.moveTo(pts[a].x, pts[a].y); ctx.lineTo(pts[b].x, pts[b].y); });
  ctx.stroke();

  // joints, sized by depth (closer = bigger)
  pts.forEach((p, i) => {
    const depth = Math.max(0.6, Math.min(1.8, 1 - p.z * 6));
    const r = (TIPS.has(i) ? 5 : 3.5) * depth;
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
    ctx.fill();
    if (TIPS.has(i)) {
      ctx.strokeStyle = CYAN;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(p.x, p.y, r * 2.2, 0, Math.PI * 2);
      ctx.stroke();
    }
  });
  ctx.shadowBlur = 0;
  palmRing(ctx, pts, t, unit * 0.55);

  // index tip: blade reticle + live coordinates
  const tip = pts[INDEX_TIP];
  reticle(ctx, tip, unit * 0.35, t);
  const raw = hand.raw[INDEX_TIP];
  ctx.strokeStyle = 'rgba(255,61,154,.7)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(tip.x + unit * 0.5, tip.y - unit * 0.3);
  ctx.lineTo(tip.x + unit * 0.9, tip.y - unit * 0.7);
  ctx.lineTo(tip.x + unit * 2.6, tip.y - unit * 0.7);
  ctx.stroke();
  mono(ctx, `BLADE  X ${(1 - raw.x).toFixed(3)}  Y ${raw.y.toFixed(3)}  Z ${raw.z.toFixed(3)}`, tip.x + unit * 0.95, tip.y - unit * 0.92, 11, PINK);
  ctx.restore();
}

export function drawGrid(ctx, W, H, t) {
  ctx.save();
  ctx.strokeStyle = 'rgba(51,240,255,.06)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (let x = (W % GRID) / 2; x < W; x += GRID) { ctx.moveTo(x, 0); ctx.lineTo(x, H); }
  for (let y = (H % GRID) / 2; y < H; y += GRID) { ctx.moveTo(0, y); ctx.lineTo(W, y); }
  ctx.stroke();
  const sy = ((t * 0.25) % 1) * H;
  const g = ctx.createLinearGradient(0, sy - 80, 0, sy);
  g.addColorStop(0, 'rgba(51,240,255,0)');
  g.addColorStop(1, 'rgba(51,240,255,.12)');
  ctx.fillStyle = g;
  ctx.fillRect(0, sy - 80, W, 80);
  ctx.restore();
}

export function drawFrame(ctx, W, H, t, stats) {
  ctx.save();
  ctx.strokeStyle = 'rgba(51,240,255,.6)';
  ctx.lineWidth = 2;
  brackets(ctx, 14, 14, W - 14, H - 14, 36);
  const live = stats.hands > 0;
  const blink = Math.sin(t * 6) > 0;
  ctx.fillStyle = live ? (blink ? PINK : 'rgba(255,61,154,.3)') : 'rgba(255,255,255,.3)';
  ctx.beginPath();
  ctx.arc(34, H - 92, 5, 0, Math.PI * 2);
  ctx.fill();
  const lines = [
    [live ? 'TRACKING  LIVE' : 'TRACKING  SEARCHING…', live ? PINK : 'rgba(255,255,255,.6)'],
    [`HANDS ${stats.hands}/2   LANDMARKS ${stats.hands * 21}`, CYAN],
    [`RENDER ${stats.fps} FPS   MODEL ${stats.hz} HZ`, CYAN],
  ];
  lines.forEach(([s, c], i) => mono(ctx, s, 48, H - 92 + i * 20, 12, c));
  ctx.restore();
}
