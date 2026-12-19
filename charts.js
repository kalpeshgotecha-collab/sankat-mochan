window.SankatCharts = (function () {
  const S = {};
  const st = id => S[id] || (S[id] = { c: [], off: 0, vis: 45, tool: "cursor", drw: [], cur: null, xh: null, drag: false, sx: 0, soff: 0, pd: 0, on: false });
  const bnd = v => {
    let mn = Infinity, mx = -Infinity;
    v.forEach(x => { mn = Math.min(mn, x.low, x.vwap || x.low); mx = Math.max(mx, x.high, x.vwap || x.high); });
    const sp = Math.max(mx - mn, 0.5);
    return { mn: mn - sp * 0.06, mx: mx + sp * 0.06 };
  };
  const rdt = (id, x) => {
    const el = document.getElementById(id === "mainIndexChart" ? "mainOhlcReadout" : "modalOhlcReadout");
    if (el && x) el.textContent = `O:${x.open.toFixed(1)} H:${x.high.toFixed(1)} L:${x.low.toFixed(1)} C:${x.close.toFixed(1)}`;
  };
  function bind(id) {
    const c = document.getElementById(id), s = st(id);
    if (!c || s.on) return;
    s.on = true;
    const pt = (cx, cy) => {
      const r = c.getBoundingClientRect(), x = cx - r.left, y = cy - r.top, pW = r.width - 62, pH = r.height - 36;
      const tot = s.c.length, cnt = Math.min(s.vis, Math.max(tot, 1)), si = Math.max(0, tot - cnt - s.off);
      const vis = s.c.slice(si, si + cnt), { mn, mx } = bnd(vis);
      const idx = si + Math.min(vis.length - 1, Math.max(0, Math.floor((Math.max(0, Math.min(pW, x - 8)) / Math.max(pW, 1)) * vis.length)));
      const pr = mx - (Math.max(0, Math.min(pH, y - 14)) / Math.max(pH, 1)) * (mx - mn);
      return { x, y, W: r.width, idx, pr };
    };
    const dn = (cx, cy) => {
      const p = pt(cx, cy); s.xh = { x: p.x, y: p.y }; rdt(id, s.c[p.idx]);
      if (s.tool === "cursor") { s.drag = true; s.sx = p.x; s.soff = s.off; }
      else if (s.tool === "hline") s.drw.push({ t: "hline", pr: p.pr });
      else if (s.tool === "vline") s.drw.push({ t: "vline", idx: p.idx });
      else s.cur = { t: s.tool, i1: p.idx, p1: p.pr, i2: p.idx, p2: p.pr };
      rnd(id);
    };
    const mv = (cx, cy) => {
      const p = pt(cx, cy); s.xh = { x: p.x, y: p.y }; rdt(id, s.c[p.idx]);
      if (s.tool === "cursor" && s.drag) {
        const sh = Math.round((p.x - s.sx) / Math.max(4, p.W / Math.max(s.vis, 10)));
        s.off = Math.max(0, Math.min(Math.max(0, s.c.length - Math.min(s.vis, s.c.length)), s.soff + sh));
      } else if (s.cur) { s.cur.i2 = p.idx; s.cur.p2 = p.pr; }
      rnd(id);
    };
    const up = () => { s.drag = false; if (s.cur) { s.drw.push(s.cur); s.cur = null; rnd(id); } };
    c.addEventListener("mousedown", e => dn(e.clientX, e.clientY));
    window.addEventListener("mousemove", e => { if (s.drag || s.cur) mv(e.clientX, e.clientY); });
    c.addEventListener("mousemove", e => { if (!s.drag && !s.cur) mv(e.clientX, e.clientY); });
    window.addEventListener("mouseup", up);
    c.addEventListener("wheel", e => { e.preventDefault(); s.vis = Math.max(12, Math.min(150, s.vis + (e.deltaY > 0 ? 5 : -5))); rnd(id); }, { passive: false });
    c.addEventListener("touchstart", e => {
      if (e.touches.length === 2) s.pd = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
      else if (e.touches.length === 1) dn(e.touches[0].clientX, e.touches[0].clientY);
    }, { passive: true });
    c.addEventListener("touchmove", e => {
      e.preventDefault();
      if (e.touches.length === 2 && s.pd > 0) {
        const d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
        if (Math.abs(s.pd - d) > 6) { s.vis = Math.max(12, Math.min(150, s.vis + (s.pd > d ? 3 : -3))); s.pd = d; rnd(id); }
      } else if (e.touches.length === 1) mv(e.touches[0].clientX, e.touches[0].clientY);
    }, { passive: false });
    c.addEventListener("touchend", () => { s.pd = 0; up(); });
  }
  function rnd(id) {
    const c = document.getElementById(id), s = st(id);
    if (!c || !s.c.length) return;
    const dpr = window.devicePixelRatio || 1, r = c.getBoundingClientRect();
    if (!r.width || !r.height) return;
    c.width = r.width * dpr; c.height = r.height * dpr;
    const ctx = c.getContext("2d"); ctx.scale(dpr, dpr);
    const W = r.width, H = r.height, dk = document.documentElement.getAttribute("data-theme") !== "light";
    ctx.fillStyle = dk ? "#1a1f2e" : "#f8fafc"; ctx.fillRect(0, 0, W, H);
    const pL = 8, pR = 54, pT = 14, pB = 22, pW = W - pL - pR, pH = H - pT - pB;
    const tot = s.c.length, cnt = Math.min(s.vis, tot);
    s.off = Math.min(s.off, Math.max(0, tot - cnt));
    const si = Math.max(0, tot - cnt - s.off), vis = s.c.slice(si, si + cnt), { mn, mx } = bnd(vis);
    const yOf = p => pT + ((mx - p) / Math.max(mx - mn, 0.01)) * pH, step = pW / Math.max(vis.length, 1);
    const xOf = i => pL + (i - si) * step + step / 2;
    ctx.strokeStyle = dk ? "#252b3b" : "#cbd5e1"; ctx.fillStyle = dk ? "#94a3b8" : "#475569"; ctx.font = "10px sans-serif";
    for (let i = 0; i <= 4; i++) {
      const v = mn + ((mx - mn) * i) / 4, y = yOf(v);
      ctx.beginPath(); ctx.moveTo(pL, y); ctx.lineTo(W - pR, y); ctx.stroke(); ctx.fillText(v.toFixed(1), W - pR + 4, y + 3);
    }
    const bw = Math.max(3, step * 0.62);
    vis.forEach((x, i) => {
      const cx = pL + i * step + step / 2, col = x.close >= x.open ? "#00e676" : "#ff5252";
      ctx.strokeStyle = col; ctx.beginPath(); ctx.moveTo(cx, yOf(x.high)); ctx.lineTo(cx, yOf(x.low)); ctx.stroke();
      const top = yOf(Math.max(x.open, x.close)), bot = yOf(Math.min(x.open, x.close));
      ctx.fillStyle = col; ctx.fillRect(cx - bw / 2, top, bw, Math.max(1.5, bot - top));
    });
    ctx.strokeStyle = "#ffab00"; ctx.lineWidth = 1.6; ctx.beginPath();
    vis.forEach((x, i) => { if (x.vwap) { const cx = pL + i * step + step / 2; i === 0 ? ctx.moveTo(cx, yOf(x.vwap)) : ctx.lineTo(cx, yOf(x.vwap)); } });
    ctx.stroke();
    (s.cur ? [...s.drw, s.cur] : s.drw).forEach(d => {
      ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 1.8;
      if (d.t === "hline") { const y = yOf(d.pr); ctx.beginPath(); ctx.moveTo(pL, y); ctx.lineTo(W - pR, y); ctx.stroke(); }
      else if (d.t === "vline") { const x = xOf(d.idx); ctx.beginPath(); ctx.moveTo(x, pT); ctx.lineTo(x, H - pB); ctx.stroke(); }
      else if (d.t === "trend") { ctx.beginPath(); ctx.moveTo(xOf(d.i1), yOf(d.p1)); ctx.lineTo(xOf(d.i2), yOf(d.p2)); ctx.stroke(); }
      else if (d.t === "rect") {
        const x1 = xOf(d.i1), y1 = yOf(d.p1), x2 = xOf(d.i2), y2 = yOf(d.p2);
        ctx.fillStyle = "rgba(56,189,248,0.14)"; ctx.fillRect(Math.min(x1, x2), Math.min(y1, y2), Math.abs(x2 - x1), Math.abs(y2 - y1));
        ctx.strokeRect(Math.min(x1, x2), Math.min(y1, y2), Math.abs(x2 - x1), Math.abs(y2 - y1));
      }
    });
    if (s.xh && s.xh.x >= pL && s.xh.x <= W - pR && s.xh.y >= pT && s.xh.y <= H - pB) {
      ctx.save(); ctx.setLineDash([4, 4]); ctx.strokeStyle = dk ? "#cbd5e1" : "#334155"; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(pL, s.xh.y); ctx.lineTo(W - pR, s.xh.y); ctx.moveTo(s.xh.x, pT); ctx.lineTo(s.xh.x, H - pB); ctx.stroke(); ctx.restore();
      const hp = mx - ((s.xh.y - pT) / Math.max(pH, 1)) * (mx - mn);
      ctx.fillStyle = "#38bdf8"; ctx.fillRect(W - pR + 1, s.xh.y - 8, pR - 2, 16);
      ctx.fillStyle = "#0b0e14"; ctx.font = "bold 10px sans-serif"; ctx.fillText(hp.toFixed(1), W - pR + 4, s.xh.y + 3);
    }
  }
  return {
    drawGauge(id, val, minV, maxV) {
      const c = document.getElementById(id); if (!c) return;
      const dpr = window.devicePixelRatio || 1, r = c.getBoundingClientRect();
      c.width = r.width * dpr; c.height = r.height * dpr;
      const ctx = c.getContext("2d"); ctx.scale(dpr, dpr);
      const W = r.width, H = r.height, cx = W / 2, cy = H - 14, rad = Math.min(W * 0.42, H - 24);
      [{ s: Math.PI, e: Math.PI * 1.35, col: "#ff5252" }, { s: Math.PI * 1.35, e: Math.PI * 1.65, col: "#ffab00" }, { s: Math.PI * 1.65, e: Math.PI * 2, col: "#00e676" }].forEach(z => {
        ctx.beginPath(); ctx.arc(cx, cy, rad, z.s, z.e); ctx.strokeStyle = z.col; ctx.lineWidth = 14; ctx.stroke();
      });
      const ang = Math.PI + Math.max(0, Math.min(1, (val - minV) / (maxV - minV))) * Math.PI;
      ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + Math.cos(ang) * (rad - 6), cy + Math.sin(ang) * (rad - 6));
      ctx.strokeStyle = document.documentElement.getAttribute("data-theme") !== "light" ? "#f1f5f9" : "#0f172a"; ctx.lineWidth = 3; ctx.stroke();
      ctx.beginPath(); ctx.arc(cx, cy, 5, 0, Math.PI * 2); ctx.fillStyle = "#38bdf8"; ctx.fill();
    },
    drawCandleChart(id, c) { const s = st(id); s.c = c || []; bind(id); if (s.c.length) rdt(id, s.c[s.c.length - 1]); rnd(id); },
    setTool(id, t) { const s = st(id); s.tool = t; s.cur = null; rnd(id); },
    clearDrawings(id) { const s = st(id); s.drw = []; s.cur = null; rnd(id); },
    drawOiBars(id, c) {
      const el = document.getElementById(id); if (!el || !c || !c.length) return;
      const dpr = window.devicePixelRatio || 1, r = el.getBoundingClientRect();
      el.width = r.width * dpr; el.height = r.height * dpr;
      const ctx = el.getContext("2d"); ctx.scale(dpr, dpr);
      const W = r.width, H = r.height, dk = document.documentElement.getAttribute("data-theme") !== "light";
      ctx.fillStyle = dk ? "#1a1f2e" : "#f8fafc"; ctx.fillRect(0, 0, W, H);
      const pL = 8, pR = 54, midY = H / 2, pW = W - pL - pR, maxA = Math.max(1000, ...c.map(x => Math.abs(x.net_oi || 0)));
      ctx.strokeStyle = dk ? "#334155" : "#94a3b8"; ctx.beginPath(); ctx.moveTo(pL, midY); ctx.lineTo(W - pR, midY); ctx.stroke();
      const step = pW / c.length, bw = Math.max(3, step * 0.62);
      c.forEach((x, i) => {
        const v = x.net_oi || 0, cx = pL + i * step + step / 2, bH = (Math.abs(v) / maxA) * (midY - 8);
        ctx.fillStyle = v >= 0 ? "#00e676" : "#ff5252";
        ctx.fillRect(cx - bw / 2, v >= 0 ? midY - bH : midY, bw, bH);
      });
    }
  };
})();
