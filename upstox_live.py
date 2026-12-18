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

def get_login_url() -> str:
    return (
        f"{BASE_API}/login/authorization/dialog"
        f"?response_type=code&client_id={UPSTOX_API_KEY}&redirect_uri={UPSTOX_REDIRECT_URI}"
    )

async def exchange_code_for_token(code: str) -> str:
    global ACCESS_TOKEN, HIST_SYNCED_DATE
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
            return ACCESS_TOKEN
    return ""

async def sync_10d_history(engine):
    global HIST_SYNCED_DATE
    today_str = datetime.now(IST).strftime("%Y-%m-%d")
    if not ACCESS_TOKEN or HIST_SYNCED_DATE == today_str:
        return

    from_date = (datetime.now(IST) - timedelta(days=30)).strftime("%Y-%m-%d")
    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}", "Accept": "application/json"}

    async with httpx.AsyncClient(timeout=10.0) as client:
        for sym, s in list(engine.stocks.items()):
            try:
                inst_key = f"NSE_EQ%7C{sym}"
                url = f"{BASE_API}/historical-candle/{inst_key}/day/{today_str}/{from_date}"
                resp = await client.get(url, headers=headers)
                if resp.status_code == 200:
                    candles = resp.json().get("data", {}).get("candles", [])
                    past_10 = candles[:10]
                    if past_10:
                        s["hist_highs"] = [float(c[2]) for c in past_10]
                        s["hist_lows"] = [float(c[3]) for c in past_10]
                        s["pdh"] = s["hist_highs"][0]
                        s["pdl"] = s["hist_lows"][0]
                    if len(candles) >= 5:
                        top_20 = candles[:20]
                        s["major_res"] = max(float(c[2]) for c in top_20)
                        s["major_sup"] = min(float(c[3]) for c in top_20)
            except Exception:
                continue
    HIST_SYNCED_DATE = today_str

async def sync_live_quotes(engine) -> bool:
    if not ACCESS_TOKEN:
        return False

    await sync_10d_history(engine)

    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}", "Accept": "application/json"}
    all_syms = list(engine.stocks.keys())
    updated_any = False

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
                    if sym in engine.stocks and val.get("last_price"):
                        s = engine.stocks[sym]
                        ltp = float(val["last_price"])
                        ohlc = val.get("ohlc", {})
                        s["ltp"] = ltp
                        if ohlc.get("open"): s["open"] = float(ohlc["open"])
                        if ohlc.get("high"): s["high"] = float(ohlc["high"])
                        if ohlc.get("low"): s["low"] = float(ohlc["low"])
                        if ohlc.get("close"): s["prev_close"] = float(ohlc["close"])
                        if val.get("average_price"): s["vwap"] = float(val["average_price"])
                        updated_any = True

        if updated_any:
            engine.last_update_str = datetime.now(IST).strftime("%H:%M:%S")
        return updated_any
    except Exception:
        return False
