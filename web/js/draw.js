// Canvas drawing for fruit (system emoji sprites), halves, bombs, blades, splats and text.
const TAU = Math.PI * 2;
const EMOJI_FONT = '"Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif';
export const FONTS = { title: 'Orbitron, sans-serif', mono: '"JetBrains Mono", ui-monospace, monospace' };

export const FRUITS = [
  { e: '🍉', juice: '#ff3b4f', size: 1.35 },
  { e: '🍊', juice: '#ffa62b', size: 1 },
  { e: '🍎', juice: '#fff1c9', size: 1 },
  { e: '🍋', juice: '#fff176', size: 0.95 },
  { e: '🥝', juice: '#9be15d', size: 0.9 },
  { e: '🍑', juice: '#ffb38a', size: 1 },
  { e: '🍍', juice: '#ffe066', size: 1.25 },
  { e: '🥭', juice: '#ffb627', size: 1 },
  { e: '🍐', juice: '#e8f5a3', size: 1 },
  { e: '🍓', juice: '#ff2d55', size: 0.85 },
];
const BOMB = '💣';

// Glyph is drawn at 200px in a 256px tile, so the visible fruit radius ≈ 100px.
const TILE = 256;
const GLYPH_R = 100;
const sprites = new Map();

function sprite(e) {
  if (sprites.has(e)) return sprites.get(e);
  const c = document.createElement('canvas');
  c.width = c.height = TILE;
  const x = c.getContext('2d');
  x.font = `200px ${EMOJI_FONT}`;
  x.textAlign = 'center';
  x.textBaseline = 'middle';
  x.fillText(e, TILE / 2, TILE / 2 + 12);
  sprites.set(e, c);
  return c;
}

function blit(ctx, e, r) {
  const s = (r / GLYPH_R) * TILE;
  ctx.drawImage(sprite(e), -s / 2, -s / 2, s, s);
}

function circle(ctx, x, y, r) {
  ctx.beginPath();
  ctx.arc(x, y, r, 0, TAU);
}

export function drawFruit(ctx, f) {
  ctx.save();
  ctx.translate(f.x, f.y);
  ctx.rotate(f.rot);
  ctx.shadowColor = 'rgba(0,0,0,.55)';
  ctx.shadowBlur = f.r * 0.5;
  ctx.shadowOffsetY = f.r * 0.2;
  blit(ctx, FRUITS[f.type].e, f.r);
  ctx.restore();
}

// A half is the sprite clipped to one side of the cut line, plus a juicy cut face.
export function drawHalf(ctx, h) {
  const t = FRUITS[h.type];
  const r = h.r;
  ctx.save();
  ctx.translate(h.x, h.y);
  ctx.rotate(h.rot);
  ctx.beginPath();
  ctx.rect(-r * 2, 0, r * 4, r * 2);
  ctx.clip();
  ctx.save();
  ctx.rotate(h.inner);
  blit(ctx, t.e, r);
  ctx.restore();
  ctx.lineCap = 'round';
  ctx.strokeStyle = t.juice;
  ctx.lineWidth = r * 0.14;
  ctx.beginPath();
  ctx.moveTo(-r * 0.5, 0);
  ctx.lineTo(r * 0.5, 0);
  ctx.stroke();
  ctx.strokeStyle = 'rgba(255,255,255,.55)';
  ctx.lineWidth = r * 0.04;
  ctx.stroke();
  ctx.restore();
}

export function drawBomb(ctx, f, time) {
  ctx.save();
  ctx.translate(f.x, f.y);
  ctx.rotate(f.rot * 0.3);
  ctx.shadowColor = 'rgba(255,30,60,.95)';
  ctx.shadowBlur = f.r * (0.7 + 0.5 * Math.sin(time * 12));
  blit(ctx, BOMB, f.r);
  ctx.restore();
  ctx.save();
  ctx.strokeStyle = `rgba(255,40,80,${0.5 + 0.4 * Math.sin(time * 12)})`;
  ctx.lineWidth = 2;
  ctx.setLineDash([6, 6]);
  ctx.lineDashOffset = -time * 40;
  circle(ctx, f.x, f.y, f.r * 1.35);
  ctx.stroke();
  ctx.restore();
}

export function drawSplat(ctx, s) {
  ctx.save();
  ctx.globalAlpha = Math.max(0, 0.6 * (1 - s.age / s.life));
  ctx.fillStyle = s.c;
  circle(ctx, s.x, s.y, s.r * 0.55);
  ctx.fill();
  for (let i = 0; i < 8; i++) {
    const a = s.seed * 50 + i * 0.8;
    const d = s.r * (0.6 + ((s.seed * (i + 3) * 97) % 1) * 0.7);
    circle(ctx, s.x + Math.cos(a) * d, s.y + Math.sin(a) * d, s.r * (0.06 + ((s.seed * (i + 7) * 31) % 1) * 0.14));
    ctx.fill();
  }
  ctx.restore();
}

export function drawParticle(ctx, p) {
  ctx.globalAlpha = Math.max(0, 1 - p.age / p.life);
  ctx.fillStyle = p.c;
  circle(ctx, p.x, p.y, p.r);
  ctx.fill();
  ctx.globalAlpha = 1;
}

export function drawBlade(ctx, b, now, trailMs, width) {
  const pts = b.pts.filter((p) => now - p.t < trailMs);
  if (pts.length < 2) return;
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  [{ color: 'rgba(51,240,255,.5)', scale: 2, blur: 26 }, { color: '#ffffff', scale: 1, blur: 8 }].forEach(({ color, scale, blur }) => {
    ctx.strokeStyle = color;
    ctx.shadowColor = '#33f0ff';
    ctx.shadowBlur = blur;
    for (let i = 1; i < pts.length; i++) {
      ctx.lineWidth = Math.max(1, (i / (pts.length - 1)) * width * scale);
      ctx.beginPath();
      ctx.moveTo(pts[i - 1].x, pts[i - 1].y);
      ctx.lineTo(pts[i].x, pts[i].y);
      ctx.stroke();
    }
  });
  ctx.restore();
}

export function drawText(ctx, text, x, y, size, color, { align = 'center', alpha = 1, font = FONTS.title, glow = true } = {}) {
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.font = `800 ${Math.round(size)}px ${font}`;
  ctx.textAlign = align;
  ctx.textBaseline = 'middle';
  ctx.lineWidth = Math.max(3, size * 0.1);
  ctx.strokeStyle = 'rgba(0,6,14,.8)';
  ctx.lineJoin = 'round';
  ctx.strokeText(text, x, y);
  if (glow) { ctx.shadowColor = color; ctx.shadowBlur = size * 0.4; }
  ctx.fillStyle = color;
  ctx.fillText(text, x, y);
  ctx.restore();
}

export function drawCross(ctx, x, y, s, color) {
  ctx.save();
  ctx.lineCap = 'round';
  ctx.strokeStyle = color;
  ctx.shadowColor = color;
  ctx.shadowBlur = 10;
  ctx.lineWidth = s * 0.28;
  ctx.beginPath();
  ctx.moveTo(x - s, y - s); ctx.lineTo(x + s, y + s);
  ctx.moveTo(x + s, y - s); ctx.lineTo(x - s, y + s);
  ctx.stroke();
  ctx.restore();
}
