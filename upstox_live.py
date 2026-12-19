import os
import httpx
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))

UPSTOX_API_KEY = os.getenv("UPSTOX_API_KEY", "").strip()
UPSTOX_API_SECRET = os.getenv("UPSTOX_API_SECRET", "").strip()
UPSTOX_REDIRECT_URI = os.getenv("UPSTOX_REDIRECT_URI", "").strip()
ACCESS_TOKEN = os.getenv("UPSTOX_ACCESS_TOKEN", "").strip()

BASE_API = "https://" + "api." + "upstox" + ".com/v2"


HIST_SYNCED_DATE = ""
CANDLE_CACHE = {}

def get_login_url() -> str:
    return (
        f"{BASE_API}/login/authorization/dialog"
        f"?response_type=code&client_id={UPSTOX_API_KEY}&redirect_uri={UPSTOX_REDIRECT_URI}"
    )

async def exchange_code_for_token(code: str) -> str:
    global ACCESS_TOKEN, HIST_SYNCED_DATE, CANDLE_CACHE
    url = f"{BASE_API}/login/authorization/token"
    payload = {
        "code": code,
        "client_id": UPSTOX_API_KEY,
        "client_secret": UPSTOX_API_SECRET,
        "redirect_uri": UPSTOX_REDIRECT_URI,
        "grant_type": "authorization_code",
    }
    headers = {"accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"}
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(url, data=payload, headers=headers)
        if resp.status_code == 200:
            ACCESS_TOKEN = resp.json().get("access_token", "")
            HIST_SYNCED_DATE = ""
            CANDLE_CACHE = {}
            return ACCESS_TOKEN
    return ""

async def sync_10d_history(engine):
    global HIST_SYNCED_DATE
    today_str = datetime.now(IST).strftime("%Y-%m-%d")
    if not ACCESS_TOKEN or HIST_SYNCED_DATE == today_str:
        return

    from_date = (datetime.now(IST) - timedelta(days=35)).strftime("%Y-%m-%d")
    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}", "Accept": "application/json"}

    async with httpx.AsyncClient(timeout=10.0) as client:
        for sym, s in list(engine.stocks.items()):
            try:
                inst_key = f"NSE_EQ%7C{sym}"
                url = f"{BASE_API}/historical-candle/{inst_key}/day/{today_str}/{from_date}"
                resp = await client.get(url, headers=headers)
                if resp.status_code == 200:
                    candles = resp.json().get("data", {}).get("candles", [])
                    if candles:
                        last_day = candles[0]
                        if s.get("ltp", 0) == 0 or len(candles) >= 1:
                            s["last_trading_open"] = float(last_day[1])
                            s["last_trading_high"] = float(last_day[2])
                            s["last_trading_low"] = float(last_day[3])
                            s["last_trading_close"] = float(last_day[4])
                            s["last_trading_date"] = str(last_day[0])[:10]
                        if len(candles) >= 2:
                            s["last_trading_prev_close"] = float(candles[1][4])
                        else:
                            s["last_trading_prev_close"] = float(last_day[1])

                    past_10 = candles[1:11] if len(candles) > 1 else candles[:10]
                    if past_10:
                        s["hist_highs"] = [float(c[2]) for c in past_10]
                        s["hist_lows"] = [float(c[3]) for c in past_10]
                        s["pdh"] = s["hist_highs"][0]
                        s["pdl"] = s["hist_lows"][0]
                    if len(candles) >= 5:
                        top_20 = candles[1:21] if len(candles) > 5 else candles[:20]
                        s["major_res"] = max(float(c[2]) for c in top_20)
                        s["major_sup"] = min(float(c[3]) for c in top_20)
            except Exception:
                continue
    HIST_SYNCED_DATE = today_str

def _aggregate_candles(candles_1m, tf_minutes):
    if not candles_1m:
        return []
    ordered = list(reversed(candles_1m))
    result = []
    bucket = []
    bucket_start = None
    for c in ordered:
        ts_str = str(c[0])
        try:
            dt = datetime.fromisoformat(ts_str)
            minute_slot = (dt.minute // tf_minutes) * tf_minutes
            slot_dt = dt.replace(minute=minute_slot, second=0, microsecond=0)
            slot_ts = int(slot_dt.timestamp())
        except Exception:
            continue
        if bucket_start is None:
            bucket_start = slot_ts
        if slot_ts != bucket_start and bucket:
            result.append({
                "time": bucket_start,
                "open": float(bucket[0][1]),
                "high": max(float(x[2]) for x in bucket),
                "low": min(float(x[3]) for x in bucket),
                "close": float(bucket[-1][4]),
                "volume": sum(float(x[5]) for x in bucket if len(x) > 5),
            })
            bucket = []
            bucket_start = slot_ts
        bucket.append(c)
    if bucket:
        result.append({
            "time": bucket_start,
            "open": float(bucket[0][1]),
            "high": max(float(x[2]) for x in bucket),
            "low": min(float(x[3]) for x in bucket),
            "close": float(bucket[-1][4]),
            "volume": sum(float(x[5]) for x in bucket if len(x) > 5),
        })
    return result[-150:]

async def sync_stock_candles(engine, sym: str):
    if not ACCESS_TOKEN or sym not in engine.stocks:
        return
    now_ts = datetime.now(IST).timestamp()
    if sym in CANDLE_CACHE and (now_ts - CANDLE_CACHE[sym]) < 20:
        return

    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}", "Accept": "application/json"}
    inst_key = f"NSE_EQ%7C{sym}"
    today_str = datetime.now(IST).strftime("%Y-%m-%d")
    from_date = (datetime.now(IST) - timedelta(days=7)).strftime("%Y-%m-%d")

    raw_1m = []
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            url_intra = f"{BASE_API}/historical-candle/intraday/{inst_key}/1minute"
            r1 = await client.get(url_intra, headers=headers)
            if r1.status_code == 200:
                raw_1m = r1.json().get("data", {}).get("candles", [])
            if not raw_1m:
                url_hist = f"{BASE_API}/historical-candle/{inst_key}/1minute/{today_str}/{from_date}"
                r2 = await client.get(url_hist, headers=headers)
                if r2.status_code == 200:
                    all_c = r2.json().get("data", {}).get("candles", [])
                    if all_c:
                        last_dt = str(all_c[0][0])[:10]
                        raw_1m = [c for c in all_c if str(c[0]).startswith(last_dt)]
        if raw_1m:
            s = engine.stocks[sym]
            c3 = _aggregate_candles(raw_1m, 3)
            c5 = _aggregate_candles(raw_1m, 5)
            if c3:
                s["candles_3m"] = c3
            if c5:
                s["candles_5m"] = c5
            CANDLE_CACHE[sym] = now_ts
    except Exception:
        pass

async def sync_live_quotes(engine) -> bool:
    if not ACCESS_TOKEN:
        return False

    await sync_10d_history(engine)

    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}", "Accept": "application/json"}
    all_syms = list(engine.stocks.keys())
    updated_any = False
    is_closed_session = False

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            for i in range(0, len(all_syms), 80):
                batch = all_syms[i:i + 80]
                keys = ",".join([f"NSE_EQ|{s}" for s in batch])
                url = f"{BASE_API}/market-quote/quotes?instrument_key={keys}"
                resp = await client.get(url, headers=headers)
                if resp.status_code != 200:
                    continue
                data = resp.json().get("data", {})
                for k, val in data.items():
                    sym = k.split(":")[-1].replace("-EQ", "")
                    if sym in engine.stocks:
                        s = engine.stocks[sym]
                        ohlc = val.get("ohlc", {})
                        ltp = float(val.get("last_price") or 0)
                        o_val = float(ohlc.get("open") or 0)
                        h_val = float(ohlc.get("high") or 0)
                        l_val = float(ohlc.get("low") or 0)
                        c_val = float(ohlc.get("close") or 0)

                        if o_val > 0 and ltp > 0:
                            s["ltp"] = ltp
                            s["open"] = o_val
                            s["high"] = h_val if h_val > 0 else ltp
                            s["low"] = l_val if l_val > 0 else ltp
                            if c_val > 0:
                                s["prev_close"] = c_val
                            if val.get("average_price"):
                                s["vwap"] = float(val["average_price"])
                            updated_any = True
                        elif s.get("last_trading_close", 0) > 0:
                            s["ltp"] = s["last_trading_close"]
                            s["open"] = s["last_trading_open"]
                            s["high"] = s["last_trading_high"]
                            s["low"] = s["last_trading_low"]
                            s["prev_close"] = s["last_trading_prev_close"]
                            if s.get("vwap", 0) == 0:
                                s["vwap"] = round((s["high"] + s["low"] + s["ltp"]) / 3, 2)
                            updated_any = True
                            is_closed_session = True

        if updated_any:
            if is_closed_session:
                sample = next(iter(engine.stocks.values()), {})
                ld = sample.get("last_trading_date", "")
                engine.last_update_str = f"Closed ({ld})" if ld else "Market Closed"
            else:
                engine.last_update_str = datetime.now(IST).strftime("%H:%M:%S")
        return updated_any
    except Exception:
        return False
