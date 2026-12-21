window.SankatCharts = (function () {
const S = {}, st = id => S[id] || (S[id] = { c: Array.of(), off: 0, vis: 45, ys: 1, yd: false, sy: 0, sys: 1, tool: "cursor", drw: Array.of(), cur: null, xh: null, drag: false, sx: 0, soff: 0, pd: 0, on: false, raf: 0 });
const fmtIst = raw => {
if (!raw && raw !== 0) return "";
const n = Number(raw);
if (!Number.isNaN(n) && n > 1e8) {
const d = new Date(n < 1e12 ? n * 1000 : n);
return d.toLocaleTimeString("en-IN", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", hour12: false });
}
const str = String(raw);
const m = str.match(/(\d{2}:\d{2})/);
return m ? m.at(1) : str.slice(-5);
};
const bnd = (v, ys) => {
let mn = Infinity, mx = -Infinity;
v.forEach(x => { mn = Math.min(mn, x.low, x.vwap || x.low); mx = Math.max(mx, x.high, x.vwap || x.high); });
const mid = (mx + mn) / 2, sp = Math.max(mx - mn, 0.5) * 0.56 * (ys || 1);
return { mn: mid - sp, mx: mid + sp };
};
const rdt = (id, x) => {
const el = document.getElementById(id === "mainIndexChart" ? "mainOhlcReadout" : "modalOhlcReadout");
if (!el || !x) return;
const oi = x.net_oi || 0, up = x.close >= x.open;
const tag = oi > 0 ? (up ? "Long Buildup" : "Short Covering") : oi < 0 ? (up ? "Long Unwinding" : "Short Buildup") : "Flat";
el.textContent = "O:" + x.open.toFixed(1) + " H:" + x.high.toFixed(1) + " L:" + x.low.toFixed(1) + " C:" + x.close.toFixed(1) + " | NetOI:" + (oi / 1000).toFixed(1) + "K (" + tag + ")";
};
const sched = id => {
const s = st(id);
if (s.raf) return;
s.raf = requestAnimationFrame(() => { s.raf = 0; rnd(id); });
};
function bind(id) {
const c = document.getElementById(id), s = st(id);
if (!c || s.on) return;
s.on = true;
const pt = (cx, cy) => {
const r = c.getBoundingClientRect(), x = cx - r.left, y = cy - r.top, pW = r.width - 62, pH = (r.height - 36) * 0.66;
const tot = s.c.length, cnt = Math.min(s.vis, Math.max(tot, 1)), si = Math.max(0, tot - cnt - s.off), vis = s.c.slice(si, si + cnt), { mn, mx } = bnd(vis, s.ys);
const idx = si + Math.min(vis.length - 1, Math.max(0, Math.floor((Math.max(0, Math.min(pW, x - 8)) / Math.max(pW, 1)) * vis.length)));
return { x, y, W: r.width, idx, pr: mx - (Math.max(0, Math.min(pH, y - 14)) / Math.max(pH, 1)) * (mx - mn) };
};
const dn = (cx, cy) => {
const p = pt(cx, cy); s.xh = { x: p.x, y: p.y }; rdt(id, s.c.at(p.idx));
if (p.x > p.W - 54) { s.yd = true; s.sy = p.y; s.sys = s.ys; }
else if (s.tool === "cursor") { s.drag = true; s.sx = p.x; s.soff = s.off; }
else if (s.tool === "hline") s.drw.push({ t: "hline", pr: p.pr });
else if (s.tool === "vline") s.drw.push({ t: "vline", idx: p.idx });
else if (s.tool === "brush") s.cur = { t: "brush", pts: Array.of({ i: p.idx, p: p.pr }) };
else s.cur = { t: s.tool, i1: p.idx, p1: p.pr, i2: p.idx, p2: p.pr };
sched(id);
};
const mv = (cx, cy) => {
const p = pt(cx, cy); s.xh = { x: p.x, y: p.y }; rdt(id, s.c.at(p.idx));
c.style.cursor = p.x > p.W - 54 ? "ns-resize" : (s.drag ? "grabbing" : "crosshair");
if (s.yd) s.ys = Math.max(0.3, Math.min(3.5, s.sys + (p.y - s.sy) * 0.008));
else if (s.tool === "cursor" && s.drag) s.off = Math.max(0, Math.min(Math.max(0, s.c.length - Math.min(s.vis, s.c.length)), s.soff + Math.round((p.x - s.sx) / Math.max(4, p.W / Math.max(s.vis, 10)))));
else if (s.cur && s.cur.t === "brush") s.cur.pts.push({ i: p.idx, p: p.pr });
else if (s.cur) { s.cur.i2 = p.idx; s.cur.p2 = p.pr; }
sched(id);
};
const up = () => { s.drag = false; s.yd = false; if (s.cur) { s.drw.push(s.cur); s.cur = null; sched(id); } };
c.addEventListener("dblclick", () => { s.vis = 45; s.off = 0; s.ys = 1; sched(id); });
c.addEventListener("mousedown", e => dn(e.clientX, e.clientY));
window.addEventListener("mousemove", e => { if (s.drag || s.cur || s.yd) mv(e.clientX, e.clientY); });
c.addEventListener("mousemove", e => { if (!s.drag && !s.cur && !s.yd) mv(e.clientX, e.clientY); });
window.addEventListener("mouseup", up);
c.addEventListener("wheel", e => { e.preventDefault(); s.vis = Math.max(12, Math.min(150, s.vis + (e.deltaY > 0 ? 5 : -5))); sched(id); }, { passive: false });
c.addEventListener("touchstart", e => { if (e.touches.length === 2) s.pd = Math.hypot(e.touches.item(0).clientX - e.touches.item(1).clientX, e.touches.item(0).clientY - e.touches.item(1).clientY); else if (e.touches.length === 1) dn(e.touches.item(0).clientX, e.touches.item(0).clientY); }, { passive: true });
c.addEventListener("touchmove", e => { e.preventDefault(); if (e.touches.length === 2 && s.pd > 0) { const d = Math.hypot(e.touches.item(0).clientX - e.touches.item(1).clientX, e.touches.item(0).clientY - e.touches.item(1).clientY); if (Math.abs(s.pd - d) > 6) { s.vis = Math.max(12, Math.min(150, s.vis + (s.pd > d ? 3 : -3))); s.pd = d; sched(id); } } else if (e.touches.length === 1) mv(e.touches.item(0).clientX, e.touches.item(0).clientY); }, { passive: false });
c.addEventListener("touchend", () => { s.pd = 0; up(); });
}function rnd(id) {
const c = document.getElementById(id), s = st(id); if (!c || !s.c.length) return;
const dpr = window.devicePixelRatio || 1, r = c.getBoundingClientRect(); if (!r.width || !r.height) return;
c.width = r.width * dpr; c.height = r.height * dpr;
const ctx = c.getContext("2d"); ctx.scale(dpr, dpr); const W = r.width, H = r.height, dk = document.documentElement.getAttribute("data-theme") !== "light";
ctx.fillStyle = dk ? "#1a1f2e" : "#f8fafc"; ctx.fillRect(0, 0, W, H);
const pL = 8, pR = 54, pT = 14, pB = 22, pW = W - pL - pR, totH = H - pT - pB, pH = totH * 0.66, oiH = totH * 0.31, oiMid = pT + pH + 8 + oiH * 0.52;
const tot = s.c.length, cnt = Math.min(s.vis, tot); s.off = Math.min(s.off, Math.max(0, tot - cnt));
const si = Math.max(0, tot - cnt - s.off), vis = s.c.slice(si, si + cnt), { mn, mx } = bnd(vis, s.ys), yOf = p => pT + ((mx - p) / Math.max(mx - mn, 0.01)) * pH, step = pW / Math.max(vis.length, 1), xOf = i => pL + (i - si) * step + step / 2;
ctx.strokeStyle = dk ? "#252b3b" : "#cbd5e1"; ctx.fillStyle = dk ? "#94a3b8" : "#475569"; ctx.font = "10px sans-serif";
for (let i = 0; i <= 4; i++) { const v = mn + ((mx - mn) * i) / 4, y = yOf(v); ctx.beginPath(); ctx.moveTo(pL, y); ctx.lineTo(W - pR, y); ctx.stroke(); ctx.fillText(v.toFixed(1), W - pR + 4, y + 3); }
const bw = Math.max(3, step * 0.62), maxOi = Math.max(1000, ...vis.map(x => Math.abs(x.net_oi || 0)));
ctx.save(); ctx.setLineDash(Array.of(3, 3)); ctx.strokeStyle = dk ? "#475569" : "#94a3b8"; ctx.beginPath(); ctx.moveTo(pL, oiMid); ctx.lineTo(W - pR, oiMid); ctx.stroke(); ctx.restore();
ctx.fillStyle = dk ? "#94a3b8" : "#475569"; ctx.fillText("OI 0", W - pR + 4, oiMid + 3);
vis.forEach((x, i) => {
const cx = pL + i * step + step / 2, col = x.close >= x.open ? "#00e676" : "#ff5252";
ctx.strokeStyle = col; ctx.beginPath(); ctx.moveTo(cx, yOf(x.high)); ctx.lineTo(cx, yOf(x.low)); ctx.stroke();
ctx.fillStyle = col; ctx.fillRect(cx - bw / 2, yOf(Math.max(x.open, x.close)), bw, Math.max(1.5, yOf(Math.min(x.open, x.close)) - yOf(Math.max(x.open, x.close))));
const ov = x.net_oi || 0, bH = (Math.abs(ov) / maxOi) * (oiH * 0.48);
ctx.fillStyle = ov >= 0 ? "rgba(0,230,118,0.9)" : "rgba(255,82,82,0.9)";
ctx.fillRect(cx - bw / 2, ov >= 0 ? oiMid - bH : oiMid, bw, Math.max(2, bH));
});
ctx.strokeStyle = "#ffab00"; ctx.lineWidth = 1.6; ctx.beginPath(); vis.forEach((x, i) => { if (x.vwap) { const cx = pL + i * step + step / 2; i === 0 ? ctx.moveTo(cx, yOf(x.vwap)) : ctx.lineTo(cx, yOf(x.vwap)); } }); ctx.stroke();
(s.cur ? Array.of(...s.drw, s.cur) : s.drw).forEach(d => {
ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2;
if (d.t === "hline") { const y = yOf(d.pr); ctx.beginPath(); ctx.moveTo(pL, y); ctx.lineTo(W - pR, y); ctx.stroke(); }
else if (d.t === "vline") { const x = xOf(d.idx); ctx.beginPath(); ctx.moveTo(x, pT); ctx.lineTo(x, H - pB); ctx.stroke(); }
else if (d.t === "brush" && d.pts.length) { ctx.beginPath(); d.pts.forEach((pt, k) => k === 0 ? ctx.moveTo(xOf(pt.i), yOf(pt.p)) : ctx.lineTo(xOf(pt.i), yOf(pt.p))); ctx.stroke(); }
else if (d.t === "trend") { ctx.beginPath(); ctx.moveTo(xOf(d.i1), yOf(d.p1)); ctx.lineTo(xOf(d.i2), yOf(d.p2)); ctx.stroke(); }
else if (d.t === "rect") { const x1 = xOf(d.i1), y1 = yOf(d.p1), x2 = xOf(d.i2), y2 = yOf(d.p2); ctx.fillStyle = "rgba(56,189,248,0.14)"; ctx.fillRect(Math.min(x1, x2), Math.min(y1, y2), Math.abs(x2 - x1), Math.abs(y2 - y1)); ctx.strokeRect(Math.min(x1, x2), Math.min(y1, y2), Math.abs(x2 - x1), Math.abs(y2 - y1)); }
});
if (s.xh && s.xh.x >= pL && s.xh.x <= W - pR && s.xh.y >= pT && s.xh.y <= H - pB) {
ctx.save(); ctx.setLineDash(Array.of(4, 4)); ctx.strokeStyle = dk ? "#cbd5e1" : "#334155"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(pL, s.xh.y); ctx.lineTo(W - pR, s.xh.y); ctx.moveTo(s.xh.x, pT); ctx.lineTo(s.xh.x, H - pB); ctx.stroke(); ctx.restore();
const hp = mx - ((s.xh.y - pT) / Math.max(pH, 1)) * (mx - mn); ctx.fillStyle = "#38bdf8"; ctx.fillRect(W - pR + 1, s.xh.y - 8, pR - 2, 16); ctx.fillStyle = "#0b0e14"; ctx.font = "bold 10px sans-serif"; ctx.fillText(hp.toFixed(1), W - pR + 4, s.xh.y + 3);
const ci = Math.min(vis.length - 1, Math.max(0, Math.floor(((s.xh.x - pL) / Math.max(pW, 1)) * vis.length))), item = vis.at(ci), tm = fmtIst(item && (item.time || item.t));
if (tm) { const tw = ctx.measureText(tm).width + 10; ctx.fillStyle = "#0f172a"; ctx.fillRect(Math.max(pL, Math.min(W - pR - tw, s.xh.x - tw / 2)), H - pB + 2, tw, 16); ctx.fillStyle = "#f8fafc"; ctx.fillText(tm, Math.max(pL + 5, Math.min(W - pR - tw + 5, s.xh.x - tw / 2 + 5)), H - pB + 13); }
}
}
return {
drawGauge(id, val, minV, maxV) {
const c = document.getElementById(id); if (!c) return; const dpr = window.devicePixelRatio || 1, r = c.getBoundingClientRect(); c.width = r.width * dpr; c.height = r.height * dpr;
const ctx = c.getContext("2d"); ctx.scale(dpr, dpr); const W = r.width, H = r.height, cx = W / 2, cy = H - 14, rad = Math.min(W * 0.42, H - 24);
Array.of({ s: 3.1416, e: 4.241, col: "#ff5252" }, { s: 4.241, e: 5.183, col: "#ffab00" }, { s: 5.183, e: 6.283, col: "#00e676" }).forEach(z => { ctx.beginPath(); ctx.arc(cx, cy, rad, z.s, z.e); ctx.strokeStyle = z.col; ctx.lineWidth = 14; ctx.stroke(); });
const ang = 3.1416 + Math.max(0, Math.min(1, (val - minV) / (maxV - minV))) * 3.1416; ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + Math.cos(ang) * (rad - 6), cy + Math.sin(ang) * (rad - 6));
ctx.strokeStyle = document.documentElement.getAttribute("data-theme") !== "light" ? "#f1f5f9" : "#0f172a"; ctx.lineWidth = 3; ctx.stroke(); ctx.beginPath(); ctx.arc(cx, cy, 5, 0, 6.283); ctx.fillStyle = "#38bdf8"; ctx.fill();
},
drawCandleChart(id, c) { const s = st(id); s.c = c || Array.of(); bind(id); if (s.c.length) rdt(id, s.c.at(-1)); sched(id); },
setTool(id, t) { const s = st(id); s.tool = t; s.cur = null; sched(id); },
clearDrawings(id) { const s = st(id); s.drw = Array.of(); s.cur = null; sched(id); },
navChart(id, act) { const s = st(id); if (act === "in") s.vis = Math.max(12, s.vis - 8); else if (act === "out") s.vis = Math.min(150, s.vis + 8); else if (act === "left") s.off = Math.min(Math.max(0, s.c.length - s.vis), s.off + 8); else if (act === "right") s.off = Math.max(0, s.off - 8); else { s.vis = 45; s.off = 0; s.ys = 1; } sched(id); },
drawOiBars() {}
};
})();
