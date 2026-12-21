import asyncio, httpx
from datetime import datetime, timezone, timedelta
from market_data import SYMBOL_ALIAS
from upstox_oi import EQ_MAP, load_instruments

IST = timezone(timedelta(hours=5, minutes=30))
BASE_API = "https://" + "api." + "upstox" + ".com/v2"
HIST_SYNCED_DATE, CANDLE_CACHE, LAST_INTRADAY_SYNC, SYNCING = "", {}, 0.0, False
INDEX_KEYS = {"NIFTY 50": "NSE_INDEX%7CNifty%2050", "BANK NIFTY": "NSE_INDEX%7CNifty%20Bank", "FINNIFTY": "NSE_INDEX%7CNifty%20Fin%20Service", "SENSEX": "BSE_INDEX%7CSENSEX"}

def _at(seq, i, d=0.0):
    try: return seq.__getitem__(i)
    except Exception: return d

def reset_hist_cache():
    global HIST_SYNCED_DATE, CANDLE_CACHE, LAST_INTRADAY_SYNC
    HIST_SYNCED_DATE, CANDLE_CACHE, LAST_INTRADAY_SYNC = "", {}, 0.0

def _agg(c1m, tf):
    if not c1m: return ()
    res, bkt, bs = list(), list(), None
    for c in reversed(c1m):
        try:
            dt = datetime.fromisoformat(str(_at(c, 0)))
            m_day = dt.hour * 60 + dt.minute
            if m_day < 555 or m_day >= 925: continue
            st = int(dt.replace(minute=(dt.minute // tf) * tf, second=0, microsecond=0).timestamp())
        except Exception: continue
        if bs is None: bs = st
        if st != bs and bkt:
            o, h, l, cl = float(_at(_at(bkt, 0), 1)), max(float(_at(x, 2)) for x in bkt), min(float(_at(x, 3)) for x in bkt), float(_at(_at(bkt, -1), 4))
            vol = sum(float(_at(x, 5)) for x in bkt if len(x) > 5)
            res.append({"time": bs, "open": o, "high": h, "low": l, "close": cl, "volume": vol, "net_oi": round((cl - o) * max(vol, 1000), 2)})
            bkt, bs = list(), st
        bkt.append(c)
    if bkt:
        o, h, l, cl = float(_at(_at(bkt, 0), 1)), max(float(_at(x, 2)) for x in bkt), min(float(_at(x, 3)) for x in bkt), float(_at(_at(bkt, -1), 4))
        vol = sum(float(_at(x, 5)) for x in bkt if len(x) > 5)
        res.append({"time": bs, "open": o, "high": h, "low": l, "close": cl, "volume": vol, "net_oi": round((cl - o) * max(vol, 1000), 2)})
    return tuple(res[-150:])

async def _fetch_sym(cl, hdr, sym, s, today, f160):
    ik = EQ_MAP.get(SYMBOL_ALIAS.get(sym, sym), "").replace("|", "%7C")
    if not ik: return
    try:
        r = await cl.get(f"{BASE_API}/historical-candle/{ik}/day/{today}/{f160}", headers=hdr)
        cs = r.json().get("data", {}).get("candles", ()) if r.status_code == 200 else ()
        if cs:
            ld = _at(cs, 0)
            s["open"], s["high"], s["low"], s["ltp"], s["volume"] = float(_at(ld, 1)), float(_at(ld, 2)), float(_at(ld, 3)), float(_at(ld, 4)), float(_at(ld, 5))
            s["prev_close"] = float(_at(_at(cs, 1), 4)) if len(cs) >= 2 else s["open"]
            s["vwap"] = round((s["high"] + s["low"] + s["ltp"]) / 3, 2)
        p105 = cs[1:106] if len(cs) > 1 else cs[:105]
        if p105:
            s["hist_highs"], s["hist_lows"] = tuple(float(_at(c, 2)) for c in p105), tuple(float(_at(c, 3)) for c in p105)
            t20 = p105[:20]
            s["avg_vol_20d"] = sum(float(_at(c, 5)) for c in t20) / max(len(t20), 1)
            s["avg_range_20d"] = sum(float(_at(c, 2)) - float(_at(c, 3)) for c in t20) / max(len(t20), 1)
    except Exception: pass

async def sync_last_trading_day(engine, hdr):
    global HIST_SYNCED_DATE, LAST_INTRADAY_SYNC, SYNCING
    now = datetime.now(IST)
    today, now_ts = now.strftime("%Y-%m-%d"), now.timestamp()
    if SYNCING or (HIST_SYNCED_DATE == today and now_ts - LAST_INTRADAY_SYNC < 15): return
    SYNCING = True
    try:
        async with httpx.AsyncClient(timeout=15.0) as cl:
            for name, key in INDEX_KEYS.items():
                if name not in engine.indices: continue
                try:
                    ri = await cl.get(f"{BASE_API}/historical-candle/intraday/{key}/1minute", headers=hdr)
                    ac = ri.json().get("data", {}).get("candles", ()) if ri.status_code == 200 else ()
                    if not ac:
                        f7 = (now - timedelta(days=7)).strftime("%Y-%m-%d")
                        r1 = await cl.get(f"{BASE_API}/historical-candle/{key}/1minute/{today}/{f7}", headers=hdr)
                        ac = r1.json().get("data", {}).get("candles", ()) if r1.status_code == 200 else ()
                    if ac:
                        d_str = str(_at(_at(ac, 0), 0))[:10]
                        dc = tuple(c for c in ac if str(_at(c, 0)).startswith(d_str))
                        if _agg(dc, 3): engine.indices[name]["candles_3m"] = _agg(dc, 3)
                        if _agg(dc, 5): engine.indices[name]["candles_5m"] = _agg(dc, 5)
                except Exception: continue
            LAST_INTRADAY_SYNC = now_ts
            if HIST_SYNCED_DATE != today:
                await load_instruments(hdr)
                f160 = (now - timedelta(days=160)).strftime("%Y-%m-%d")
                for name, key in INDEX_KEYS.items():
                    if name not in engine.indices: continue
                    r = await cl.get(f"{BASE_API}/historical-candle/{key}/day/{today}/{f160}", headers=hdr)
                    cs = r.json().get("data", {}).get("candles", ()) if r.status_code == 200 else ()
                    if cs:
                        ld, idx = _at(cs, 0), engine.indices[name]
                        idx["open"], idx["high"], idx["low"], idx["ltp"] = float(_at(ld, 1)), float(_at(ld, 2)), float(_at(ld, 3)), float(_at(ld, 4))
                        idx["prev_close"] = float(_at(_at(cs, 1), 4)) if len(cs) >= 2 else idx["open"]
                        idx["vwap"], idx["last_date"] = round((idx["high"] + idx["low"] + idx["ltp"]) / 3, 2), str(_at(ld, 0))[:10]
                items = tuple(engine.stocks.items())
                for i in range(0, len(items), 25):
                    await asyncio.gather(*(_fetch_sym(cl, hdr, sym, s, today, f160) for sym, s in items[i:i + 25]))
                HIST_SYNCED_DATE = today
    finally: SYNCING = False
