// Turns fingertip positions into blades (trails) and reports new swipe segments.
export const BLADE = { ttl: 220, trailMs: 150, smoothing: 0.7, matchDist: 0.3 };

let uid = 0;

function addPoint(b, p, now) {
  const prev = b.pts[b.pts.length - 1];
  now = p.t ?? now;
  const k = BLADE.smoothing;
  const pt = prev ? { x: prev.x + (p.x - prev.x) * k, y: prev.y + (p.y - prev.y) * k, t: now } : { ...p, t: now };
  const pts = [...b.pts.filter((q) => now - q.t < BLADE.trailMs), pt];
  return { ...b, pts, seen: now, segs: prev ? [...b.segs, { a: prev, b: pt }] : b.segs };
}

function matchHands(pool, tips, now, W) {
  const used = new Set();
  const moved = tips.map((p) => {
    let best = null;
    let bestD = W * BLADE.matchDist;
    pool.forEach((b) => {
      const last = b.pts[b.pts.length - 1];
      if (used.has(b.id) || !last) return;
      const d = Math.hypot(last.x - p.x, last.y - p.y);
      if (d < bestD) { bestD = d; best = b; }
    });
    if (best) used.add(best.id);
    return addPoint(best || { id: ++uid, kind: 'hand', pts: [], segs: [], seen: now }, p, now);
  });
  return [...pool.filter((b) => !used.has(b.id)), ...moved];
}

// hands: array of screen points, or null if no new camera frame. mouse: array of {x,y,t} since last frame.
export function updateBlades(blades, now, hands, mouse, W) {
  const alive = blades
    .filter((b) => now - b.seen < BLADE.ttl)
    .map((b) => ({ ...b, segs: [] }));
  const handPool = alive.filter((b) => b.kind === 'hand');
  const mousePool = alive.filter((b) => b.kind === 'mouse');
  const handBlades = hands ? matchHands(handPool, hands, now, W) : handPool;
  const mouseBlades = mouse && mouse.length
    ? [mouse.reduce((b, p) => addPoint(b, p, now), mousePool[0] || { id: ++uid, kind: 'mouse', pts: [], segs: [], seen: now })]
    : mousePool;
  return [...handBlades, ...mouseBlades];
}

// Speed of a segment in screen-widths per second.
export function segSpeed(seg, W) {
  const d = Math.hypot(seg.b.x - seg.a.x, seg.b.y - seg.a.y);
  return (d / Math.max(seg.b.t - seg.a.t, 1)) * 1000 / W;
}

export function segDist(px, py, a, b) {
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const len = dx * dx + dy * dy;
  const t = len ? Math.max(0, Math.min(1, ((px - a.x) * dx + (py - a.y) * dy) / len)) : 0;
  return Math.hypot(px - (a.x + t * dx), py - (a.y + t * dy));
}
