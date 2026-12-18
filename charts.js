window.SankatCharts = {
  drawGauge(canvasId, value, minV, maxV) {
    const c = document.getElementById(canvasId);
    if (!c) return;
    const dpr = window.devicePixelRatio || 1;
    const r = c.getBoundingClientRect();
    c.width = r.width * dpr;
    c.height = r.height * dpr;
    const ctx = c.getContext("2d");
    ctx.scale(dpr, dpr);
    const W = r.width, H = r.height;
    const cx = W / 2, cy = H - 14;
    const rad = Math.min(W * 0.42, H - 24);
    const lw = 14;

    const zones = [
      { s: Math.PI, e: Math.PI * 1.35, col: "#ff5252" },
      { s: Math.PI * 1.35, e: Math.PI * 1.65, col: "#ffab00" },
      { s: Math.PI * 1.65, e: Math.PI * 2, col: "#00e676" }
    ];
    zones.forEach(z => {
      ctx.beginPath();
      ctx.arc(cx, cy, rad, z.s, z.e);
      ctx.strokeStyle = z.col;
      ctx.lineWidth = lw;
      ctx.stroke();
    });

    const pct = Math.max(0, Math.min(1, (value - minV) / (maxV - minV)));
    const ang = Math.PI + pct * Math.PI;
    const nx = cx + Math.cos(ang) * (rad - 6);
    const ny = cy + Math.sin(ang) * (rad - 6);

    const isDark = document.documentElement.getAttribute("data-theme") !== "light";
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(nx, ny);
    ctx.strokeStyle = isDark ? "#f1f5f9" : "#0f172a";
    ctx.lineWidth = 3;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(cx, cy, 5, 0, Math.PI * 2);
    ctx.fillStyle = "#38bdf8";
    ctx.fill();
  },

  drawCandleChart(canvasId, candles) {
    const c = document.getElementById(canvasId);
    if (!c || !candles || !candles.length) return;
    const dpr = window.devicePixelRatio || 1;
    const r = c.getBoundingClientRect();
    c.width = r.width * dpr;
    c.height = r.height * dpr;
    const ctx = c.getContext("2d");
    ctx.scale(dpr, dpr);
    const W = r.width, H = r.height;
    const isDark = document.documentElement.getAttribute("data-theme") !== "light";

    ctx.fillStyle = isDark ? "#1a1f2e" : "#f8fafc";
    ctx.fillRect(0, 0, W, H);

    const padL = 8, padR = 50, padT = 12, padB = 18;
    const pW = W - padL - padR, pH = H - padT - padB;

    let minP = Infinity, maxP = -Infinity;
    candles.forEach(x => {
      minP = Math.min(minP, x.low, x.vwap || x.low);
      maxP = Math.max(maxP, x.high, x.vwap || x.high);
    });
    const span = Math.max(maxP - minP, 0.5);
    minP -= span * 0.05;
    maxP += span * 0.05;
    const yOf = p => padT + ((maxP - p) / (maxP - minP)) * pH;

    ctx.strokeStyle = isDark ? "#252b3b" : "#cbd5e1";
    ctx.fillStyle = isDark ? "#94a3b8" : "#475569";
    ctx.font = "10px sans-serif";
    for (let i = 0; i <= 3; i++) {
      const v = minP + ((maxP - minP) * i) / 3;
      const y = yOf(v);
      ctx.beginPath();
      ctx.moveTo(padL, y);
      ctx.lineTo(W - padR, y);
      ctx.stroke();
      ctx.fillText(v.toFixed(1), W - padR + 4, y + 3);
    }

    const step = pW / candles.length;
    const bw = Math.max(3, step * 0.6);
    candles.forEach((x, i) => {
      const cx = padL + i * step + step / 2;
      const col = x.close >= x.open ? "#00e676" : "#ff5252";
      ctx.strokeStyle = col;
      ctx.beginPath();
      ctx.moveTo(cx, yOf(x.high));
      ctx.lineTo(cx, yOf(x.low));
      ctx.stroke();
      const top = yOf(Math.max(x.open, x.close));
      const bot = yOf(Math.min(x.open, x.close));
      ctx.fillStyle = col;
      ctx.fillRect(cx - bw / 2, top, bw, Math.max(1.5, bot - top));
    });

    ctx.strokeStyle = "#ffab00";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    candles.forEach((x, i) => {
      if (!x.vwap) return;
      const cx = padL + i * step + step / 2;
      if (i === 0) ctx.moveTo(cx, yOf(x.vwap));
      else ctx.lineTo(cx, yOf(x.vwap));
    });
    ctx.stroke();
  },

  drawOiBars(canvasId, candles) {
    const c = document.getElementById(canvasId);
    if (!c || !candles || !candles.length) return;
    const dpr = window.devicePixelRatio || 1;
    const r = c.getBoundingClientRect();
    c.width = r.width * dpr;
    c.height = r.height * dpr;
    const ctx = c.getContext("2d");
    ctx.scale(dpr, dpr);
    const W = r.width, H = r.height;
    const isDark = document.documentElement.getAttribute("data-theme") !== "light";

    ctx.fillStyle = isDark ? "#1a1f2e" : "#f8fafc";
    ctx.fillRect(0, 0, W, H);

    const padL = 8, padR = 50, midY = H / 2;
    const pW = W - padL - padR;
    const maxAbs = Math.max(1000, ...candles.map(x => Math.abs(x.net_oi || 0)));

    ctx.strokeStyle = isDark ? "#334155" : "#94a3b8";
    ctx.beginPath();
    ctx.moveTo(padL, midY);
    ctx.lineTo(W - padR, midY);
    ctx.stroke();

    const step = pW / candles.length;
    const bw = Math.max(3, step * 0.62);
    candles.forEach((x, i) => {
      const val = x.net_oi || 0;
      const cx = padL + i * step + step / 2;
      const barH = (Math.abs(val) / maxAbs) * (midY - 8);
      ctx.fillStyle = val >= 0 ? "#00e676" : "#ff5252";
      if (val >= 0) ctx.fillRect(cx - bw / 2, midY - barH, bw, barH);
      else ctx.fillRect(cx - bw / 2, midY, bw, barH);
    });
  }
};
