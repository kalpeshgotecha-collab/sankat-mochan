let latestData = null;
let selectedIndex = "NIFTY 50";
let selectedTf = "3m";
let selectedSector = null;
let pulseSubTab = "gainers";
let modalStockSymbol = null;
let modalTf = "3m";

function toggleTheme() {
  const root = document.documentElement;
  const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
  root.setAttribute("data-theme", next);
  localStorage.setItem("sm_theme", next);
  if (latestData) renderAll();
}

function setChartTool(canvasId, toolName, btn) {
  const barId = canvasId === "mainIndexChart" ? "mainToolbar" : "modalToolbar";
  const bar = document.getElementById(barId);
  if (bar) bar.querySelectorAll(".tool-btn").forEach(b => b.classList.remove("active"));
  if (btn) btn.classList.add("active");
  if (window.SankatCharts) window.SankatCharts.setTool(canvasId, toolName);
}

function clearChartDrawings(canvasId) {
  if (window.SankatCharts) window.SankatCharts.clearDrawings(canvasId);
}

async function checkAuthStatus() {
  try {
    const res = await fetch("/api/auth/status");
    const data = await res.json();
    const btn = document.getElementById("upstoxLoginBtn");
    if (!btn) return;
    btn.textContent = data.connected ? "🟢 Upstox Live" : "🔑 Login Upstox";
    btn.className = data.connected ? "login-btn connected" : "login-btn";
  } catch (e) {}
}

function switchTab(tab) {
  document.querySelectorAll(".nav-tab, .m-tab").forEach(b => b.classList.remove("active"));
  document.querySelectorAll(`[data-tab="${tab}"]`).forEach(b => b.classList.add("active"));
    const map = {
    all: Array.of("sec-apex", "sec-sectors", "sec-drill", "sec-boost", "sec-beacon", "sec-pulse"),
    apex: Array.of("sec-apex"),
    sectors: Array.of("sec-sectors", "sec-drill"),
    boost: Array.of("sec-boost"),
    beacon: Array.of("sec-beacon"),
    pulse: Array.of("sec-pulse")
  };

  
  const showSet = new Set(map.hasOwnProperty(tab) ? map[tab] : map.all);
  Array.of("sec-apex", "sec-sectors", "sec-drill", "sec-boost", "sec-beacon", "sec-pulse").forEach(id => {
    const el = document.getElementById(id);
    if (el) el.style.display = showSet.has(id) ? "" : "none";
  });
  if (latestData) renderApex(latestData);
}

function setPulseSub(sub, btn) {
  pulseSubTab = sub;
  document.querySelectorAll("#pulseSubTabs .sub-btn").forEach(b => b.classList.remove("active"));
  if (btn) btn.classList.add("active");
  if (latestData) renderPulseLists(latestData);
}

function selectIndex(idxName) {
  selectedIndex = idxName;
  if (latestData) renderApex(latestData);
}

function setIndexTf(tf, btn) {
  selectedTf = tf;
  document.querySelectorAll("#idxTfTabs .sub-btn").forEach(b => b.classList.remove("active"));
  if (btn) btn.classList.add("active");
  if (latestData) renderApex(latestData);
}

function renderAll() {
  if (!latestData) return;
  const d = latestData;
  document.getElementById("liveTime").textContent = d.time || "--:--:--";
  document.getElementById("advCount").textContent = `▲ ${d.advances}`;
  document.getElementById("decCount").textContent = `▼ ${d.declines} (${d.total_fno} F&O)`;
  document.getElementById("idxCards").innerHTML = Object.values(d.indices).map(idx => {
    const cls = idx.chg_pct >= 0 ? "g-txt" : "r-txt";
    const sign = idx.chg_pct >= 0 ? "+" : "";
    const border = idx.name === selectedIndex ? "border-color: var(--accent);" : "";
    return `<div class="idx-box" style="${border}" onclick="selectIndex('${idx.name}')">
      <div class="idx-top"><span>${idx.name}</span><span>PCR ${idx.pcr}</span></div>
      <div class="idx-val ${cls}">${idx.ltp.toLocaleString("en-IN")}</div>
      <div class="idx-meta"><span class="${cls}">${sign}${idx.chg_pct}%</span><span>${idx.sentiment_badge} (${idx.sentiment})</span></div>
    </div>`;
  }).join("");
  renderApex(d);
  renderSectors(d);
  renderBoost(d);
  renderBeacon(d);
  renderPulseLists(d);
}

function renderApex(d) {
  const idx = d.indices[selectedIndex] || Object.values(d.indices).at(0);
  if (!idx) return;
  document.getElementById("pcrVal").textContent = idx.pcr.toFixed(2);
  document.getElementById("pcrLbl").textContent = idx.pcr_label;
  document.getElementById("pcrLbl").className = `gauge-lbl ${idx.pcr >= 1.05 ? "g-txt" : (idx.pcr < 0.85 ? "r-txt" : "")}`;
  document.getElementById("sentVal").textContent = `${idx.sentiment} / 100`;
  document.getElementById("sentLbl").textContent = idx.sentiment_badge;
  document.getElementById("sentLbl").className = `gauge-lbl ${idx.sentiment >= 60 ? "g-txt" : (idx.sentiment <= 40 ? "r-txt" : "")}`;
  window.SankatCharts.drawGauge("pcrGaugeCanvas", idx.pcr, 0.5, 1.6);
  window.SankatCharts.drawGauge("sentGaugeCanvas", idx.sentiment, 0, 100);
  document.getElementById("chartIdxTitle").textContent = `${idx.name} (${selectedTf.toUpperCase()}) • VWAP: ${idx.vwap}`;
  const candles = selectedTf === "5m" ? idx.candles_5m : idx.candles_3m;
  window.SankatCharts.drawCandleChart("mainIndexChart", candles);
  window.SankatCharts.drawOiBars("mainOiBarChart", candles);
}

function renderSectors(d) {
  document.getElementById("sectorBars").innerHTML = d.v_slope_sectors.map(s => {
    const isPos = s.score >= 0;
    const pct = Math.min(100, Math.abs(s.score) * 8);
    return `<div class="sec-row" onclick="showSectorDrill('${s.sector}')">
      <span>${s.sector} (${s.stock_count})</span>
      <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${isPos ? "var(--green)" : "var(--red)"};"></div></div>
      <span class="${isPos ? "g-txt" : "r-txt"}" style="text-align:right;">${isPos ? "+" : ""}${s.score}</span>
    </div>`;
  }).join("");
  if (!selectedSector && d.v_slope_sectors.length) selectedSector = d.v_slope_sectors.at(0).sector;
  if (selectedSector) showSectorDrill(selectedSector);
}

function showSectorDrill(secName) {
  selectedSector = secName;
  if (!latestData) return;
  document.getElementById("drillSectorName").textContent = `${secName} Stocks`;
  const list = latestData.sector_drilldown[secName] || Array.of();
  document.getElementById("sectorDrillBody").innerHTML = list.map(st => {
    const isUp = st.chg_pct >= 0;
    const cls = isUp ? "g-txt" : "r-txt";
    return `<tr class="clickable" onclick="openStockModal('${st.symbol}')">
      <td class="${cls}"><strong>${isUp ? "▲" : "▼"}</strong></td>
      <td><strong>${st.symbol}</strong></td>
      <td><strong>${st.r_factor}x</strong></td>
      <td class="${cls}">${st.chg_pct > 0 ? "+" : ""}${st.chg_pct}%</td>
      <td>${st.ltp}</td>
    </tr>`;
  }).join("");
}

function renderBoost(d) {
  const list = d.boost || Array.of();
  document.getElementById("boostBody").innerHTML = list.map(st => {
    const isUp = st.side === "UP" || st.chg_pct >= 0;
    const cls = isUp ? "g-txt" : "r-txt";
    return `<tr class="clickable" onclick="openStockModal('${st.symbol}')">
      <td class="${cls}"><strong>${isUp ? "▲" : "▼"}</strong></td>
      <td><strong>${st.symbol}</strong><br><span style="font-size:10px;color:var(--muted)">${st.sector}</span></td>
      <td><span class="badge ${isUp ? "badge-g" : "badge-r"}">${st.r_factor}x</span></td>
      <td class="${cls}"><strong>${st.chg_pct > 0 ? "+" : ""}${st.chg_pct}%</strong></td>
      <td>${st.ltp}</td>
    </tr>`;
  }).join("");
}

function renderBeacon(d) {
  const list = d.beacon || Array.of();
  document.getElementById("beaconBody").innerHTML = list.map(st => {
    const isBull = st.bo_type === "BULLISH BREAKOUT";
    const cls = isBull ? "g-txt" : "r-txt";
    return `<tr class="clickable" onclick="openStockModal('${st.symbol}')">
      <td class="${cls}"><strong>${isBull ? "▲" : "▼"}</strong></td>
      <td><strong>${st.symbol}</strong><br><span class="badge ${isBull ? "badge-g" : "badge-r"}" style="font-size:9px;">${st.bo_desc}</span></td>
      <td><strong>${st.r_factor}x</strong></td>
      <td class="${cls}"><strong>${st.chg_pct > 0 ? "+" : ""}${st.chg_pct}%</strong></td>
      <td>${st.ltp}</td>
    </tr>`;
  }).join("");
}

function renderPulseLists(d) {
  const list = d.pulse[pulseSubTab] || Array.of();
  document.getElementById("pulseBody").innerHTML = list.map(st => {
    const isUp = st.chg_pct >= 0;
    const cls = isUp ? "g-txt" : "r-txt";
    return `<tr class="clickable" onclick="openStockModal('${st.symbol}')">
      <td class="${cls}"><strong>${isUp ? "▲" : "▼"}</strong></td>
      <td><strong>${st.symbol}</strong></td>
      <td class="${cls}"><strong>${st.chg_pct > 0 ? "+" : ""}${st.chg_pct}%</strong></td>
      <td>${st.ltp}</td>
      <td style="font-size:11px;color:var(--muted)">${st.sector}</td>
    </tr>`;
  }).join("");
}

async function openStockModal(symbol) {
  modalStockSymbol = symbol;
  document.getElementById("stockModal").classList.add("open");
  await loadStockChartData();
}

function closeStockModal() {
  document.getElementById("stockModal").classList.remove("open");
  modalStockSymbol = null;
}

async function setModalTf(tf) {
  modalTf = tf;
  await loadStockChartData();
}

async function loadStockChartData() {
  if (!modalStockSymbol) return;
  const res = await fetch(`/api/stock/${modalStockSymbol}`);
  if (!res.ok) return;
  const data = await res.json();
  document.getElementById("modalTitle").textContent = `${data.symbol} (${data.sector}) • ₹${data.ltp} • R-Fac: ${data.r_factor}x`;
  window.SankatCharts.drawCandleChart("stockModalChart", modalTf === "5m" ? data.candles_5m : data.candles_3m);
}

function connectWebSocket() {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${location.host}/ws/live`);
  ws.onmessage = ev => { latestData = JSON.parse(ev.data); renderAll(); };
  ws.onclose = () => setTimeout(connectWebSocket, 2000);
}

window.addEventListener("DOMContentLoaded", () => {
  const saved = localStorage.getItem("sm_theme");
  if (saved) document.documentElement.setAttribute("data-theme", saved);
  if (window.location.search.includes("login=success")) {
    const btn = document.getElementById("upstoxLoginBtn");
    if (btn) {
      btn.textContent = "🟢 Upstox Live";
      btn.className = "login-btn connected";
    }
    window.history.replaceState({}, document.title, "/");
  }
  checkAuthStatus();
  setInterval(checkAuthStatus, 5000);
  connectWebSocket();
});


