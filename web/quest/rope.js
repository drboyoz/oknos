// Adapted from Oknos web/app.js (MIT, see repository licence)
let ropeIds = 0;
const fmt = (v) => (Math.round(v * 100) / 100).toString();
const polyline = (pts) => "M" + pts.map(([x, y]) => `${fmt(x)} ${fmt(y)}`).join(" L");

function ropeSegments(kind, { width = 600, a = 4.2, n = 22, R = 32, steps = 6 } = {}) {
  // Two strands crossing over and under: along a line, or around a ring (r = R ± a·sin(nθ)).
  const segs = { A: [], B: [] };
  const count = kind === "ring" ? 2 * n : 2 * n + 1;
  for (let k = 0; k < count; k++) {
    for (const [s, sg] of [["A", 1], ["B", -1]]) {
      const pts = [];
      for (let i = 0; i <= steps; i++) {
        if (kind === "ring") {
          const t0 = (k - 0.5) * Math.PI / n, t1 = (k + 0.5) * Math.PI / n;
          const th = t0 + (t1 - t0) * i / steps, r = R + sg * a * Math.sin(n * th);
          pts.push([50 + r * Math.sin(th), 50 - r * Math.cos(th)]);
        } else {
          const u0 = Math.max(0, (k - 0.5) / (2 * n)), u1 = Math.min(1, (k + 0.5) / (2 * n));
          const u = u0 + (u1 - u0) * i / steps;
          pts.push([width * u, sg * a * Math.sin(2 * Math.PI * n * u)]);
        }
      }
      segs[s].push([polyline(pts), (k % 2 === 0) === (s === "A")]);
    }
  }
  return { segs, count };
}

function ropeStrands({ segs }, upto, strokeW, gap, box) {
  const id = `rope-${++ropeIds}`;
  const pick = (over) => ["A", "B"].flatMap(s => segs[s].filter(([, o], i) => o === over && i < upto).map(([d]) => d)).join(" ");
  const [x, y, w, hh] = box;
  return `<defs><mask id="${id}" maskUnits="userSpaceOnUse" x="${x}" y="${y}" width="${w}" height="${hh}">`
    + `<rect x="${x}" y="${y}" width="${w}" height="${hh}" fill="#fff"/>`
    + `<path d="${pick(true)}" fill="none" stroke="#000" stroke-width="${strokeW + 2 * gap}" stroke-linecap="round"/></mask></defs>`
    + `<g fill="none" style="stroke:var(--accent)" stroke-width="${strokeW}" stroke-linecap="round" stroke-linejoin="round">`
    + `<path mask="url(#${id})" d="${pick(false)}"/><path d="${pick(true)}"/></g>`;
}

function ropeUpto(frac, count) {
  // How much of a rope is plaited: floored, so 99.x% never draws as whole (one rule for every learned share,
  // 2026-12-12), and anything above nothing shows at least one twist.
  if (!(frac > 0)) return 0;
  return Math.min(count, Math.max(1, Math.floor(frac * count + 1e-9)));
}

function ropeBar(done, total, cls = "") {
  // Progress as a plaited rope: plaited as far as you have got, a faint dotted line after (the brand's "session bar").
  const frac = total ? Math.min(1, done / total) : 1;
  const width = 600, rope = ropeSegments("line", { width });
  const upto = ropeUpto(frac, rope.count);
  const end = width * upto / rope.count;
  const rest = upto < rope.count
    ? `<path d="M${fmt(upto ? end + 8 : 0)} 0 H${width}" style="stroke:var(--line)" stroke-width="3.4" stroke-dasharray="1 9" stroke-linecap="round"/>`
    : "";
  const pct = Math.floor(frac * 100 + 1e-9);
  return String(`<svg class="rope-bar ${cls}" viewBox="-6 -10 ${width + 12} 20" preserveAspectRatio="xMinYMid meet" `
    + `role="progressbar" aria-label="${t("recall")}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${pct}">`
    + rest + (upto ? ropeStrands(rope, upto, 4.6, 1.6, [-6, -10, width + 12, 20]) : "") + `</svg>`);
}

function ropeRing(frac, label = "", size = 36) {
  // A stage's ring: it closes as the stage is learned. The label (the lesson's number) sits inside.
  const rope = ropeSegments("ring", { n: 5, a: 5, steps: 8 });
  const upto = ropeUpto(Math.min(1, frac), rope.count);
  const dotted = `<circle cx="50" cy="50" r="32" fill="none" style="stroke:var(--line)" stroke-width="5" stroke-dasharray="1.5 9" stroke-linecap="round"/>`;
  const text = label === "" ? "" : `<text x="50" y="62" text-anchor="middle" font-size="34" font-weight="700" style="fill:var(--accent)">${label}</text>`;
  return String(`<svg class="ring" width="${size}" height="${size}" viewBox="0 0 100 100" aria-hidden="true">`
    + dotted + (upto ? ropeStrands(rope, upto, 8.4, 1.8, [0, 0, 100, 100]) : "") + text + `</svg>`);
}

