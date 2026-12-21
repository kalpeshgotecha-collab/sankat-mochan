import os, httpx
from datetime import datetime, timezone, timedelta
from market_data import SYMBOL_ALIAS
from upstox_oi import EQ_MAP, sync_option_chains, sync_future_oi
from upstox_hist import _at, _agg, CANDLE_CACHE, reset_hist_cache, sync_last_trading_day

IST = timezone(timedelta(hours=5, minutes=30))
UPSTOX_API_KEY = os.getenv("UPSTOX_API_KEY", "").strip()
UPSTOX_API_SECRET = os.getenv("UPSTOX_API_SECRET", "").strip()
UPSTOX_REDIRECT_URI = os.getenv("UPSTOX_REDIRECT_URI", "").strip()
ACCESS_TOKEN = os.getenv("UPSTOX_ACCESS_TOKEN", "").strip()
BASE_API = "https://" + "api." + "upstox" + ".com/v2"
INITIAL_QUOTE_DONE = False

def get_login_url() -> str:
    return f"{BASE_API}/login/authorization/dialog?response_type=code&client_id={UPSTOX_API_KEY}&redirect_uri={UPSTOX_REDIRECT_URI}"

async def exchange_code_for_token(code: str) -> str:
    global ACCESS_TOKEN, INITIAL_QUOTE_DONE
    payload = {"code": code, "client_id": UPSTOX_API_KEY, "client_secret": UPSTOX_API_SECRET, "redirect_uri": UPSTOX_REDIRECT_URI, "grant_type": "authorization_code"}
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(f"{BASE_API}/login/authorization/token", data=payload, headers={"accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"})
        if resp.status_code == 200:
            ACCESS_TOKEN, INITIAL_QUOTE_DONE = resp.json().get("access_token", ""), False
            reset_hist_cache()
            return ACCESS_TOKEN
    return ""

async def sync_stock_candles(engine, sym: str):
    if not ACCESS_TOKEN or sym not in engine.stocks: return
    now = datetime.now(IST).timestamp()
    if sym in CANDLE_CACHE and (now - CANDLE_CACHE[sym]) < 20: return
    hdr = {"Authorization": f"Bearer {ACCESS_TOKEN}", "Accept": "application/json"}
    ik = EQ_MAP.get(SYMBOL_ALIAS.get(sym, sym), "").replace("|", "%7C")
    if not ik: return
    today, f7 = datetime.now(IST).strftime("%Y-%m-%d"), (datetime.now(IST) - timedelta(days=7)).strftime("%Y-%m-%d")
    try:
        async with httpx.AsyncClient(timeout=8.0) as cl:
            r1 = await cl.get(f"{BASE_API}/historical-candle/intraday/{ik}/1minute", headers=hdr)
            raw = r1.json().get("data", {}).get("candles", ()) if r1.status_code == 200 else ()
            if not raw:
                r2 = await cl.get(f"{BASE_API}/historical-candle/{ik}/1minute/{today}/{f7}", headers=hdr)
                ac = r2.json().get("data", {}).get("candles", ()) if r2.status_code == 200 else ()
                if ac:
                    dt_s = str(_at(_at(ac, 0), 0))[:10]
                    raw = tuple(c for c in ac if str(_at(c, 0)).startswith(dt_s))
        if raw:
            s = engine.stocks[sym]
            if _agg(raw, 3): s["candles_3m"] = _agg(raw, 3)
            if _agg(raw, 5): s["candles_5m"] = _agg(raw, 5)
            orb = tuple(c for c in raw if "09:15" <= str(_at(c, 0))[11:16] < "09:30")
            if orb: s["orb_high"], s["orb_low"] = max(float(_at(c, 2)) for c in orb), min(float(_at(c, 3)) for c in orb)
            CANDLE_CACHE[sym] = now
    except Exception: pass

async def sync_live_quotes(engine) -> bool:
    global INITIAL_QUOTE_DONE
    if not ACCESS_TOKEN: return False
    hdr = {"Authorization": f"Bearer {ACCESS_TOKEN}", "Accept": "application/json"}
    await sync_last_trading_day(engine, hdr)
    now = datetime.now(IST)
    m_now = now.hour * 60 + now.minute
    is_mkt = (now.weekday() < 5) and (555 <= m_now <= 930)
    if not is_mkt and INITIAL_QUOTE_DONE:
        return True
    syms, live = tuple(engine.stocks.keys()), False
    rev = {EQ_MAP.get(SYMBOL_ALIAS.get(s, s), ""): s for s in syms}
    rev_sym = {SYMBOL_ALIAS.get(s, s): s for s in syms}
    try:
        async with httpx.AsyncClient(timeout=10.0) as cl:
            ik = "NSE_INDEX|Nifty 50,NSE_INDEX|Nifty Bank,NSE_INDEX|Nifty Fin Service,BSE_INDEX|SENSEX"
            ri = await cl.get(f"{BASE_API}/market-quote/quotes?instrument_key={ik}", headers=hdr)
            if ri.status_code == 200:
                mp = {"Nifty 50": "NIFTY 50", "Nifty Bank": "BANK NIFTY", "Nifty Fin Service": "FINNIFTY", "SENSEX": "SENSEX"}
                for k, v in ri.json().get("data", {}).items():
                    oh, lv = v.get("ohlc") or {}, float(v.get("last_price") or 0)
                    ov = float(oh.get("open") or 0)
                    if lv > 0:
                        for rk, tn in mp.items():
                            if rk in k and tn in engine.indices:
                                ix = engine.indices[tn]
                                ix["ltp"] = lv
                                if ov > 0: ix["open"], ix["high"], ix["low"] = ov, float(oh.get("high") or lv), float(oh.get("low") or lv)
                                cl_p = float(v.get("prev_close") or v.get("cp") or (lv - float(v.get("net_change") or 0)) or 0)
                                if cl_p > 0: ix["prev_close"] = cl_p
                                live = True
            for i in range(0, len(syms), 80):
                ks = ",".join(EQ_MAP.get(SYMBOL_ALIAS.get(s, s), "") for s in syms[i:i + 80] if EQ_MAP.get(SYMBOL_ALIAS.get(s, s), ""))
                rp = await cl.get(f"{BASE_API}/market-quote/quotes?instrument_key={ks}", headers=hdr)
                if rp.status_code != 200: continue
                for k, v in rp.json().get("data", {}).items():
                    sym = rev.get(v.get("instrument_token", ""), "") or rev_sym.get(k.split(":")[-1], "")
                    if sym in engine.stocks:
                        s, oh, ltp = engine.stocks[sym], v.get("ohlc") or {}, float(v.get("last_price") or 0)
                        ov = float(oh.get("open") or 0)
                        if ltp > 0:
                            nc = float(v.get("net_change") or 0)
                            cl_p = float(v.get("prev_close") or v.get("cp") or (ltp - nc if nc != 0 else 0) or 0)
                            s["ltp"], s["volume"] = ltp, float(v.get("volume") or s.get("volume") or 0)
                            s["open"] = ov if ov > 0 else (cl_p if cl_p > 0 else ltp)
                            s["high"] = float(oh.get("high") or ltp)
                            s["low"] = float(oh.get("low") or ltp)
                            if cl_p > 0: s["prev_close"] = cl_p
                            if v.get("average_price"): s["vwap"] = float(v["average_price"])
                            live = True
            await sync_option_chains(cl, hdr, engine)
            await sync_future_oi(cl, hdr, engine)
        if live: INITIAL_QUOTE_DONE = True
        ld = engine.indices.get("NIFTY 50", {}).get("last_date", "")
        engine.last_update_str = now.strftime("%H:%M:%S") if is_mkt else (f"Closed ({ld})" if ld else "Market Closed")
        return True
    except Exception: return False
