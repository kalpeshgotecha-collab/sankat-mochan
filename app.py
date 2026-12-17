import streamlit as st
import requests
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime
import pytz

st.set_page_config(page_title="સંકટ મોચન • SANKAT MOCHAN", page_icon="⚡", layout="wide")
IST = pytz.timezone("Asia/Kolkata")

st.markdown("""
<style>
    .stApp { background-color: #0b0e14; color: #e2e8f0; }
    .header-box { background: linear-gradient(90deg, #131824 0%, #1e2538 100%); padding: 14px 20px; border-radius: 12px; border: 1px solid #2d3748; display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }
    .header-title { font-size: 22px; font-weight: 800; color: #f8fafc; }
    .header-sub { font-size: 12px; color: #38bdf8; font-weight: 600; }
    .metric-card { background-color: #131824; border: 1px solid #263044; border-radius: 10px; padding: 12px 15px; text-align: center; margin-bottom: 10px; }
    .badge-bull { background: rgba(16,185,129,0.18); color: #10b981; padding: 3px 8px; border-radius: 5px; font-weight: 700; font-size: 12px; }
    .badge-bear { background: rgba(239,68,68,0.18); color: #ef4444; padding: 3px 8px; border-radius: 5px; font-weight: 700; font-size: 12px; }
    .badge-side { background: rgba(245,158,11,0.18); color: #f59e0b; padding: 3px 8px; border-radius: 5px; font-weight: 700; font-size: 12px; }
    .stock-row { background-color: #131824; border: 1px solid #1f2937; border-radius: 8px; padding: 10px 14px; margin-bottom: 8px; display: flex; justify-content: space-between; align-items: center; }
    div[data-baseweb="tab-list"] { gap: 6px; background-color: #131824; padding: 6px; border-radius: 10px; }
    button[data-baseweb="tab"] { background-color: transparent !important; color: #94a3b8 !important; font-weight: 700 !important; }
    button[aria-selected="true"] { background-color: #2563eb !important; color: #ffffff !important; border-radius: 8px !important; }
</style>
""", unsafe_allow_html=True)

TOKEN = st.secrets.get("UPSTOX_ACCESS_TOKEN", "")
HEADERS = {"Accept": "application/json", "Authorization": f"Bearer {TOKEN}"}
now_ist = datetime.now(IST).strftime("%d %b %Y • %I:%M:%S %p IST")

st.markdown(f'<div class="header-box"><div><div class="header-title">⚡ संकट मोचन • SANKAT MOCHAN</div><div class="header-sub">NSE F&O INSTITUTIONAL SCANNER & OPTION APEX</div></div><div style="text-align:right; font-size:12px; color:#94a3b8;"><div>🟢 Upstox API Engine</div><div>{now_ist}</div></div></div>', unsafe_allow_html=True)

if not TOKEN:
    st.warning("⚠️ Upstox Access Token હવે પછીના છેલ્લા સ્ટેપમાં ઉમેરતા જ લાઈવ ડેટા શરૂ થઈ જશે.")

SECTORS = {
    "Private Bank": ["HDFCBANK", "ICICIBANK", "AXISBANK", "KOTAKBANK", "INDUSINDBK", "FEDERALBNK", "IDFCFIRSTB", "RBLBANK"],
    "PSU Bank": ["SBIN", "BANKBARODA", "PNB", "CANBK", "UNIONBANK", "INDIANB"],
    "Financial/NBFC": ["BAJFINANCE", "BAJAJFINSV", "SHRIRAMFIN", "CHOLAFIN", "MUTHOOTFIN", "PFC", "RECLTD", "JIOFIN", "SBILIFE", "HDFCLIFE"],
    "IT": ["TCS", "INFY", "HCLTECH", "WIPRO", "TECHM", "LTIM", "PERSISTENT", "COFORGE", "MPHASIS"],
    "Auto & Ancillaries": ["M&M", "MARUTI", "TATAMOTORS", "BAJAJ-AUTO", "EICHERMOT", "HEROMOTOCO", "TVSMOTOR", "BHARATFORG", "MOTHERSON"],
    "Pharma & Health": ["SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "APOLLOHOSP", "LUPIN", "AUROPHARMA", "TORNTPHARM", "ALKEM"],
    "Metal & Mining": ["TATASTEEL", "HINDALCO", "JSWSTEEL", "VEDL", "NMDC", "NATIONALUM", "JINDALSTEL", "SAIL"],
    "Energy & Oil/Gas": ["RELIANCE", "ONGC", "NTPC", "POWERGRID", "BPCL", "IOC", "GAIL", "TATAPOWER", "ADANIPOWER"],
    "FMCG": ["HINDUNILVR", "ITC", "NESTLEIND", "BRITANNIA", "TATACONSUM", "GODREJCP", "DABUR", "MARICO", "VBL"],
    "Cap Goods & Defence": ["LT", "HAL", "BEL", "SIEMENS", "ABB", "BHEL", "CUMMINSIND", "POLYCAB", "DIXON"],
    "Realty": ["DLF", "GODREJPROP", "LODHA", "OBEROIRLTY", "PRESTIGE", "PHOENIXLTD"],
    "Consumer & Retail": ["TITAN", "TRENT", "ASIANPAINT", "PIDILITIND", "HAVELLS", "VOLTAS", "PAGEIND", "JUBLFOOD"],
    "Cement & Chem": ["ULTRACEMCO", "GRASIM", "AMBUJACEM", "SHREECEM", "SRF", "PIIND", "UPL", "DEEPAKNTR"],
    "Telecom & Media": ["BHARTIARTL", "IDEA", "INDUSTOWER", "TATACOMM", "ZEEL", "PVRINOX"]
}
ALL_STOCKS = sorted(list(set(s for slist in SECTORS.values() for s in slist)))
STOCK_TO_SECTOR = {s: sec for sec, slist in SECTORS.items() for s in slist}

BASE_API = "https://api." + "upstox.com" + "/v2"




@st.cache_data(ttl=12)
def fetch_live_quotes(symbols):
    if not TOKEN:
        return pd.DataFrame()
    records = []
    for i in range(0, len(symbols), 100):
        batch = symbols[i:i+100]
        keys = ",".join([f"NSE_EQ|{s}" for s in batch])
        url = f"{BASE_API}/market-quote/quotes?symbol={keys}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=6).json()
            if r.get("status") == "success":
                for k, v in r.get("data", {}).items():
                    sym = k.split(":")[-1]
                    ohlc = v.get("ohlc", {})
                    ltp = v.get("last_price", 0)
                    op = ohlc.get("open", ltp) or ltp
                    hi = ohlc.get("high", ltp) or ltp
                    lo = ohlc.get("low", ltp) or ltp
                    vol = v.get("volume", 0)
                    avg_p = v.get("average_price", ltp) or ltp
                    pct_open = ((ltp - op) / op * 100) if op > 0 else 0
                    records.append({
                        "Symbol": sym, "Sector": STOCK_TO_SECTOR.get(sym, "F&O"),
                        "LTP": ltp, "Open": op, "High": hi, "Low": lo,
                        "VWAP": avg_p, "Volume": vol,
                        "PctOpen": round(pct_open, 2),
                        "AboveVWAP": ltp >= avg_p
                    })
        except Exception:
            pass
    return pd.DataFrame(records)

@st.cache_data(ttl=15)
def fetch_index_candles_and_oi(index_name, tf):
    idx_map = {
        "NIFTY 50": "NSE_INDEX|Nifty 50",
        "BANK NIFTY": "NSE_INDEX|Nifty Bank",
        "FINNIFTY": "NSE_INDEX|Nifty Fin Service",
        "SENSEX": "BSE_INDEX|SENSEX"
    }
    inst_key = idx_map[index_name]
    url = f"{BASE_API}/historical-candle/intraday/{inst_key}/1minute"
    df = pd.DataFrame()
    try:
        r = requests.get(url, headers=HEADERS, timeout=6).json()
        candles = r.get("data", {}).get("candles", [])
        if candles:
            df = pd.DataFrame(candles, columns=["Time", "Open", "High", "Low", "Close", "Volume", "OI"])
            df["Time"] = pd.to_datetime(df["Time"])
            df = df.sort_values("Time").reset_index(drop=True)
            rule = "3min" if tf == "3m" else "5min"
            df = df.set_index("Time").resample(rule).agg({
                "Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"
            }).dropna().reset_index()
            tp = (df["High"] + df["Low"] + df["Close"]) / 3
            df["VWAP"] = (tp * df["Volume"].replace(0, 1)).cumsum() / df["Volume"].replace(0, 1).cumsum()
    except Exception:
        pass

    pcr, net_oi_diff = 1.0, 0
    try:
        today_str = datetime.now(IST).strftime("%Y-%m-%d")
        exp_url = f"{BASE_API}/option/contract?instrument_key={inst_key}"
        er = requests.get(exp_url, headers=HEADERS, timeout=5).json()
        expiries = sorted(list(set(c["expiry"] for c in er.get("data", []) if c["expiry"] >= today_str)))
        if expiries:
            oc_url = f"{BASE_API}/option/chain?instrument_key={inst_key}&expiry_date={expiries[0]}"
            ocr = requests.get(oc_url, headers=HEADERS, timeout=6).json()
            ce_chg, pe_chg = 0, 0
            for row in ocr.get("data", []):
                ce = row.get("call_options", {}).get("market_data", {})
                pe = row.get("put_options", {}).get("market_data", {})
                ce_chg += (ce.get("oi", 0) - ce.get("prev_oi", 0))
                pe_chg += (pe.get("oi", 0) - pe.get("prev_oi", 0))
            net_oi_diff = pe_chg - ce_chg
            if ce_chg > 0:
                pcr = round(max(pe_chg, 0) / ce_chg, 2)
    except Exception:
        pass
    return df, pcr, net_oi_diff
df_live = fetch_live_quotes(ALL_STOCKS)

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🎯 Option Apex", "📊 Sector Scope", "🚀 Intraday Boost", "⚡ Breakout Beacon", "💓 Market Pulse"
])

with tab1:
    c1, c2 = st.columns([3, 1])
    with c1:
        sel_idx = st.radio("Index", ["NIFTY 50", "BANK NIFTY", "FINNIFTY", "SENSEX"], horizontal=True, label_visibility="collapsed")
    with c2:
        sel_tf = st.radio("Timeframe", ["3m", "5m"], horizontal=True, label_visibility="collapsed")

    df_idx, intraday_pcr, net_oi_val = fetch_index_candles_and_oi(sel_idx, sel_tf)

    score = 50
    if not df_idx.empty:
        last_c = df_idx.iloc[-1]
        score += 18 if last_c["Close"] > last_c["VWAP"] else -18
    if intraday_pcr > 1.15:
        score += 18
    elif intraday_pcr < 0.85:
        score -= 18
    if net_oi_val > 0:
        score += 14
    elif net_oi_val < 0:
        score -= 14
    score = max(0, min(100, score))

    if score >= 60:
        sig_text, sig_class = "BULLISH", "badge-bull"
    elif score <= 40:
        sig_text, sig_class = "BEARISH", "badge-bear"
    else:
        sig_text, sig_class = "SIDEWAYS / NO TRADE", "badge-side"

    m1, m2, m3 = st.columns(3)
    with m1:
        st.markdown(f'<div class="metric-card"><div style="font-size:12px;color:#94a3b8;">SENTIMENT METER</div><div style="font-size:24px;font-weight:800;">{score}/100</div><span class="{sig_class}">{sig_text}</span></div>', unsafe_allow_html=True)
    with m2:
        arrow = "↑" if intraday_pcr >= 1.0 else "↓"
        pcr_col = "#10b981" if intraday_pcr >= 1.0 else "#ef4444"
        st.markdown(f'<div class="metric-card"><div style="font-size:12px;color:#94a3b8;">INTRADAY PCR (ΔOI)</div><div style="font-size:24px;font-weight:800;color:{pcr_col};">{intraday_pcr} {arrow}</div></div>', unsafe_allow_html=True)
    with m3:
        oi_col = "#10b981" if net_oi_val >= 0 else "#ef4444"
        oi_lbl = "Put Writing" if net_oi_val >= 0 else "Call Writing"
        st.markdown(f'<div class="metric-card"><div style="font-size:12px;color:#94a3b8;">NET INTRADAY OI</div><div style="font-size:22px;font-weight:800;color:{oi_col};">{net_oi_val:+,}</div><div style="font-size:11px;color:#94a3b8;">{oi_lbl}</div></div>', unsafe_allow_html=True)

    if not df_idx.empty:
        df_idx["NetOI_Bar"] = (df_idx["Close"] - df_idx["Open"]) * df_idx["Volume"].replace(0, 1)
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=[0.7, 0.3])
        fig.add_trace(go.Candlestick(
            x=df_idx["Time"], open=df_idx["Open"], high=df_idx["High"], low=df_idx["Low"], close=df_idx["Close"],
            increasing_line_color="#10b981", decreasing_line_color="#ef4444", name=sel_idx
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=df_idx["Time"], y=df_idx["VWAP"], mode="lines", line=dict(color="#f59e0b", width=2), name="VWAP"
        ), row=1, col=1)
        bar_colors = ["#10b981" if v >= 0 else "#ef4444" for v in df_idx["NetOI_Bar"]]
        fig.add_trace(go.Bar(x=df_idx["Time"], y=df_idx["NetOI_Bar"], marker_color=bar_colors, name="Net OI"), row=2, col=1)
        fig.update_layout(height=460, template="plotly_dark", paper_bgcolor="#0b0e14", plot_bgcolor="#131824", xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=20, b=10), showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("📡 લાઈવ માર્કેટ સમયમાં અહીં 3m/5m કેન્ડલસ્ટિક ચાર્ટ (માત્ર VWAP સાથે) અને નીચે Net OI બાર્સ દેખાશે.")

with tab2:
    if not df_live.empty:
        sec_stats = []
        for sec_name, syms in SECTORS.items():
            sub = df_live[df_live["Symbol"].isin(syms)]
            if not sub.empty:
                avg_pct = sub["PctOpen"].mean()
                vwap_dom = (sub["AboveVWAP"].sum() / len(sub)) * 100
                score_sec = round((avg_pct * 20) + ((vwap_dom - 50) * 0.5), 1)
                sec_stats.append({"Sector": sec_name, "Score": score_sec, "PctOpen": round(avg_pct, 2)})
        df_sec = pd.DataFrame(sec_stats)
        bull_sec = df_sec[df_sec["Score"] >= 0].sort_values("Score", ascending=False)
        bear_sec = df_sec[df_sec["Score"] < 0].sort_values("Score", ascending=False)
        v_slope_df = pd.concat([bull_sec, bear_sec]).reset_index(drop=True)

        colors = ["#10b981" if s >= 0 else "#ef4444" for s in v_slope_df["Score"]]
        fig_sec = go.Figure(go.Bar(
            x=v_slope_df["Sector"], y=v_slope_df["Score"], marker_color=colors,
            text=v_slope_df["PctOpen"].apply(lambda x: f"{x:+.2f}%"), textposition="outside"
        ))
        fig_sec.update_layout(title="V-Slope Sector Strength", height=350, template="plotly_dark", paper_bgcolor="#0b0e14", plot_bgcolor="#131824", margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig_sec, use_container_width=True)

        chosen_sec = st.selectbox("🔍 1-Click Sector Drilldown:", v_slope_df["Sector"].tolist())
        top_sec = df_live[df_live["Sector"] == chosen_sec].copy()
        top_sec["AbsMove"] = top_sec["PctOpen"].abs()
        for _, r in top_sec.sort_values("AbsMove", ascending=False).head(5).iterrows():
            b_cls = "badge-bull" if r["PctOpen"] >= 0 else "badge-bear"
            vwap_tag = "Above VWAP" if r["AboveVWAP"] else "Below VWAP"
            st.markdown(f'<div class="stock-row"><div><b>{r["Symbol"]}</b> <small style="color:#94a3b8;">• ₹{r["LTP"]} • {vwap_tag}</small></div><span class="{b_cls}">{r["PctOpen"]:+.2f}%</span></div>', unsafe_allow_html=True)

with tab3:
    if not df_live.empty:
        adv = int((df_live["PctOpen"] > 0).sum())
        dec = int((df_live["PctOpen"] < 0).sum())
        st.markdown(f"**Active F&O:** `{len(df_live)}` • **Advances:** `{adv}` 🟢 • **Declines:** `{dec}` 🔴 • **Live:** `{datetime.now(IST).strftime('%H:%M:%S')}`")
        df_boost = df_live.copy()
        df_boost["BoostScore"] = df_boost["PctOpen"].abs() * np.log1p(df_boost["Volume"])
        for rank, (_, r) in enumerate(df_boost.sort_values("BoostScore", ascending=False).head(15).iterrows(), 1):
            b_cls = "badge-bull" if r["PctOpen"] >= 0 else "badge-bear"
            tag = "Above VWAP" if r["AboveVWAP"] else "Below VWAP"
            st.markdown(f'<div class="stock-row"><div><b>#{rank} {r["Symbol"]}</b> <small style="color:#38bdf8;">({r["Sector"]})</small><br><small style="color:#94a3b8;">LTP: ₹{r["LTP"]} • Vol: {r["Volume"]:,} • {tag}</small></div><span class="{b_cls}">{r["PctOpen"]:+.2f}%</span></div>', unsafe_allow_html=True)

with tab4:
    if not df_live.empty:
        df_brk = df_live[((df_live["LTP"] >= df_live["High"] * 0.997) & (df_live["PctOpen"] > 1.0)) | ((df_live["LTP"] <= df_live["Low"] * 1.003) & (df_live["PctOpen"] < -1.0))].copy()
        df_brk["AbsMove"] = df_brk["PctOpen"].abs()
        st.markdown(f"**Tracked F&O:** `{len(df_live)}` • **Active Signals:** `{len(df_brk)}` • **Live:** `{datetime.now(IST).strftime('%H:%M:%S')}`")
        for _, r in df_brk.sort_values("AbsMove", ascending=False).head(15).iterrows():
            b_cls, lbl = ("badge-bull", "BREAKOUT") if r["PctOpen"] > 0 else ("badge-bear", "BREAKDOWN")
            st.markdown(f'<div class="stock-row"><div><b>{r["Symbol"]}</b> <span class="{b_cls}">{lbl}</span><br><small style="color:#94a3b8;">Vol: {r["Volume"]:,}</small></div><div><b>₹{r["LTP"]}</b> <span class="{b_cls}">{r["PctOpen"]:+.2f}%</span></div></div>', unsafe_allow_html=True)

with tab5:
    if not df_live.empty:
        col_g, col_l = st.columns(2)
        with col_g:
            st.markdown("**📈 Top F&O Gainers**")
            for i, (_, r) in enumerate(df_live[df_live["PctOpen"] > 0].sort_values("PctOpen", ascending=False).head(15).iterrows(), 1):
                st.markdown(f'<div class="stock-row"><span><b>#{i} {r["Symbol"]}</b> <small style="color:#94a3b8;">{r["Sector"]}</small></span><span class="badge-bull">+{r["PctOpen"]:.2f}%</span></div>', unsafe_allow_html=True)
        with col_l:
            st.markdown("**📉 Top F&O Losers**")
            for i, (_, r) in enumerate(df_live[df_live["PctOpen"] < 0].sort_values("PctOpen", ascending=True).head(15).iterrows(), 1):
                st.markdown(f'<div class="stock-row"><span><b>#{i} {r["Symbol"]}</b> <small style="color:#94a3b8;">{r["Sector"]}</small></span><span class="badge-bear">{r["PctOpen"]:.2f}%</span></div>', unsafe_allow_html=True)

        st.markdown("---")
        col_ol, col_oh = st.columns(2)
        with col_ol:
            st.markdown("**🟢 OPEN = LOW (Buyers Control)**")
            ol_df = df_live[(df_live["Open"] - df_live["Low"]).abs() / df_live["Open"].replace(0, 1) <= 0.001].sort_values("PctOpen", ascending=False).head(10)
            for _, r in ol_df.iterrows():
                st.markdown(f'<div class="stock-row"><span><b>{r["Symbol"]}</b> (₹{r["Open"]})</span><span class="badge-bull">{r["PctOpen"]:+.2f}%</span></div>', unsafe_allow_html=True)
        with col_oh:
            st.markdown("**🔴 OPEN = HIGH (Sellers Control)**")
            oh_df = df_live[(df_live["High"] - df_live["Open"]).abs() / df_live["Open"].replace(0, 1) <= 0.001].sort_values("PctOpen", ascending=True).head(10)
            for _, r in oh_df.iterrows():
                st.markdown(f'<div class="stock-row"><span><b>{r["Symbol"]}</b> (₹{r["Open"]})</span><span class="badge-bear">{r["PctOpen"]:+.2f}%</span></div>', unsafe_allow_html=True)
