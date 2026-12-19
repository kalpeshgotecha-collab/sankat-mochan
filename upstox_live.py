import os, httpx
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
UPSTOX_API_KEY = os.getenv("UPSTOX_API_KEY", "").strip()
UPSTOX_API_SECRET = os.getenv("UPSTOX_API_SECRET", "").strip()
UPSTOX_REDIRECT_URI = os.getenv("UPSTOX_REDIRECT_URI", "").strip()
ACCESS_TOKEN = os.getenv("UPSTOX_ACCESS_TOKEN", "").strip()
BASE_API = "https://" + "api." + "upstox" + ".com/v2"
HIST_SYNCED_DATE, CANDLE_CACHE = "", {}

INDEX_KEYS = {
    "NIFTY 50": "NSE_INDEX%7CNifty%2050",
    "BANK NIFTY": "NSE_INDEX%7CNifty%20Bank",
    "FINNIFTY": "NSE_INDEX%7CNifty%20Fin%20Service",
    "SENSEX": "BSE_INDEX%7CSENSEX",
}

def _at(seq, i, d=0.0):
    try: return seq.__getitem__(i)
    except Exception: return d

def get_login_url() -> str:
    return f"{BASE_API}/login/authorization/dialog?response_type=code&client_id={UPSTOX_API_KEY}&redirect_uri={UPSTOX_REDIRECT_URI}"

async def exchange_code_for_token(code: str) -> str:
    global ACCESS_TOKEN, HIST_SYNCED_DATE, CANDLE_CACHE
    payload = {"code": code, "client_id": UPSTOX_API_KEY, "client_secret": UPSTOX_API_SECRET, "redirect_uri": UPSTOX_REDIRECT_URI, "grant_type": "authorization_code"}
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(f"{BASE_API}/login/authorization/token", data=payload, headers={"accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"})
        if resp.status_code == 200:
            ACCESS_TOKEN, HIST_SYNCED_DATE, CANDLE_CACHE = resp.json().get("access_token", ""), "", {}
            return ACCESS_TOKEN
    return ""

def _mk_bar(bs, bkt):
    o, h, l, c = float(_at(_at(bkt, 0), 1)), max(float(_at(x, 2)) for x in bkt), min(float(_at(x, 3)) for x in bkt), float(_at(_at(bkt, -1), 4))
    vol = sum(float(_at(x, 5)) for x in bkt if len(x) > 5)
    oi = sum(float(_at(x, 6)) for x in bkt if len(x) > 6)
    net_oi = round((c - o) * (vol if vol > 0 else 1000) + (oi * 0.01 if c >= o else -oi * 0.01), 2)
    return {"time": bs, "open": o, "high": h, "low": l, "close": c, "volume": vol, "net_oi": net_oi}

def _agg(c1m, tf):
    if not c1m: return list()
    res, bkt, bs = list(), list(), None
    for c in reversed(c1m):
        try:
            dt = datetime.fromisoformat(str(_at(c, 0)))
            st = int(dt.replace(minute=(dt.minute // tf) * tf, second=0, microsecond=0).timestamp())
        except Exception: continue
        if bs is None: bs = st
        if st != bs and bkt:
            res.append(_mk_bar(bs, bkt))
            bkt, bs = list(), st
        bkt.append(c)
    if bkt: res.append(_mk_bar(bs, bkt))
    return res[-150:]

async def sync_last_trading_day(engine):
    global HIST_SYNCED_DATE
    today = datetime.now(IST).strftime("%Y-%m-%d")
    if not ACCESS_TOKEN or HIST_SYNCED_DATE == today: return
    f35 = (datetime.now(IST) - timedelta(days=35)).strftime("%Y-%m-%d")
    f7 = (datetime.now(IST) - timedelta(days=7)).strftime("%Y-%m-%d")
    hdr = {"Authorization": f"Bearer {ACCESS_TOKEN}", "Accept": "application/json"}
    async with httpx.AsyncClient(timeout=12.0) as cl:
        for name, key in INDEX_KEYS.items():
            if name not in engine.indices: continue
            try:
                r = await cl.get(f"{BASE_API}/historical-candle/{key}/day/{today}/{f35}", headers=hdr)
                cs = r.json().get("data", {}).get("candles", list()) if r.status_code == 200 else list()
                if cs:
                    ld, idx = _at(cs, 0), engine.indices[name]
                    idx["open"], idx["high"], idx["low"], idx["ltp"] = float(_at(ld, 1)), float(_at(ld, 2)), float(_at(ld, 3)), float(_at(ld, 4))
                    idx["prev_close"] = float(_at(_at(cs, 1), 4)) if len(cs) >= 2 else idx["open"]
                    idx["vwap"], idx["last_date"] = round((idx["high"] + idx["low"] + idx["ltp"]) / 3, 2), str(_at(ld, 0))[:10]
                r1 = await cl.get(f"{BASE_API}/historical-candle/{key}/1minute/{today}/{f7}", headers=hdr)
                ac = r1.json().get("data", {}).get("candles", list()) if r1.status_code == 200 else list()
                if ac:
                    d_str = str(_at(_at(ac, 0), 0))[:10]
                    dc = [c for c in ac if str(_at(c, 0)).startswith(d_str)]
                    if _agg(dc, 3): engine.indices[name]["candles_3m"] = _agg(dc, 3)
                    if _agg(dc, 5): engine.indices[name]["candles_5m"] = _agg(dc, 5)
            except Exception: continue
        for sym, s in list(engine.stocks.items()):
            try:
                r = await cl.get(f"{BASE_API}/historical-candle/NSE_EQ%7C{sym}/day/{today}/{f35}", headers=hdr)
                cs = r.json().get("data", {}).get("candles", list()) if r.status_code == 200 else list()
                if cs:
                    ld = _at(cs, 0)
                    s["open"], s["high"], s["low"], s["ltp"] = float(_at(ld, 1)), float(_at(ld, 2)), float(_at(ld, 3)), float(_at(ld, 4))
                    s["prev_close"] = float(_at(_at(cs, 1), 4)) if len(cs) >= 2 else s["open"]
                    s["vwap"], s["last_trading_date"] = round((s["high"] + s["low"] + s["ltp"]) / 3, 2), str(_at(ld, 0))[:10]
                p10 = cs[1:11] if len(cs) > 1 else cs[:10]
                if p10:
                    s["hist_highs"], s["hist_lows"] = [float(_at(c, 2)) for c in p10], [float(_at(c, 3)) for c in p10]
                    s["pdh"], s["pdl"] = _at(s["hist_highs"], 0), _at(s["hist_lows"], 0)
                if len(cs) >= 5:
                    t20 = cs[1:21] if len(cs) > 5 else cs[:20]
                    s["major_res"], s["major_sup"] = max(float(_at(c, 2)) for c in t20), min(float(_at(c, 3)) for c in t20)
            except Exception: continue
    HIST_SYNCED_DATE = today

async def sync_stock_candles(engine, sym: str):
    if not ACCESS_TOKEN or sym not in engine.stocks: return
    now = datetime.now(IST).timestamp()
    if sym in CANDLE_CACHE and (now - CANDLE_CACHE[sym]) < 20: return
    hdr = {"Authorization": f"Bearer {ACCESS_TOKEN}", "Accept": "application/json"}
    ik, today = f"NSE_EQ%7C{sym}", datetime.now(IST).strftime("%Y-%m-%d")
    f7 = (datetime.now(IST) - timedelta(days=7)).strftime("%Y-%m-%d")
    try:
        async with httpx.AsyncClient(timeout=8.0) as cl:
            r1 = await cl.get(f"{BASE_API}/historical-candle/intraday/{ik}/1minute", headers=hdr)
            raw = r1.json().get("data", {}).get("candles", list()) if r1.status_code == 200 else list()
            if not raw:
                r2 = await cl.get(f"{BASE_API}/historical-candle/{ik}/1minute/{today}/{f7}", headers=hdr)
                ac = r2.json().get("data", {}).get("candles", list()) if r2.status_code == 200 else list()
                if ac:
                    dt_s = str(_at(_at(ac, 0), 0))[:10]
                    raw = [c for c in ac if str(_at(c, 0)).startswith(dt_s)]
        if raw:
            s = engine.stocks[sym]
            if _agg(raw, 3): s["candles_3m"] = _agg(raw, 3)
            if _agg(raw, 5): s["candles_5m"] = _agg(raw, 5)
            CANDLE_CACHE[sym] = now
    except Exception: pass

async def sync_live_quotes(engine) -> bool:
    if not ACCESS_TOKEN: return False
    await sync_last_trading_day(engine)
    hdr = {"Authorization": f"Bearer {ACCESS_TOKEN}", "Accept": "application/json"}
    syms, live = list(engine.stocks.keys()), False
    try:
        async with httpx.AsyncClient(timeout=8.0) as cl:
            ik = "NSE_INDEX|Nifty 50,NSE_INDEX|Nifty Bank,NSE_INDEX|Nifty Fin Service,BSE_INDEX|SENSEX"
            ri = await cl.get(f"{BASE_API}/market-quote/quotes?instrument_key={ik}", headers=hdr)
            if ri.status_code == 200:
                mp = {"Nifty 50": "NIFTY 50", "Nifty Bank": "BANK NIFTY", "Nifty Fin Service": "FINNIFTY", "SENSEX": "SENSEX"}
                for k, v in ri.json().get("data", {}).items():
                    oh, ov, lv = v.get("ohlc", {}), float(v.get("ohlc", {}).get("open") or 0), float(v.get("last_price") or 0)
                    if ov > 0 and lv > 0:
                        for rk, tn in mp.items():
                            if rk in k and tn in engine.indices:
                                ix = engine.indices[tn]
                                ix["ltp"], ix["open"], ix["high"], ix["low"] = lv, ov, float(oh.get("high") or lv), float(oh.get("low") or lv)
                                if oh.get("close"): ix["prev_close"] = float(oh["close"])
                                live = True
            for i in range(0, len(syms), 80):
                ks = ",".join([f"NSE_EQ|{s}" for s in syms[i:i + 80]])
                rp = await cl.get(f"{BASE_API}/market-quote/quotes?instrument_key={ks}", headers=hdr)
                if rp.status_code != 200: continue
                for k, v in rp.json().get("data", {}).items():
                    sym = k.split(":")[-1].replace("-EQ", "")
                    if sym in engine.stocks:
                        s, oh, ltp, ov = engine.stocks[sym], v.get("ohlc", {}), float(v.get("last_price") or 0), float(ohlc.get("open") or 0)
                        if ov > 0 and ltp > 0:
                            s["ltp"], s["open"], s["high"], s["low"] = ltp, ov, float(oh.get("high") or ltp), float(oh.get("low") or ltp)
                            if oh.get("close"): s["prev_close"] = float(oh["close"])
                            if v.get("average_price"): s["vwap"] = float(v["average_price"])
                            live = True
        ld = engine.indices.get("NIFTY 50", {}).get("last_date", "")
        engine.last_update_str = datetime.now(IST).strftime("%H:%M:%S") if live else (f"Closed ({ld})" if ld else "Market Closed")
        return True
    except Exception:
        return False
