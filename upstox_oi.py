import gzip, json, httpx
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
BASE_API = "https://" + "api." + "upstox" + ".com/v2"
EQ_MAP, FUT_MAP, EXP_MAP = {}, {}, {}

async def load_instruments(hdr):
    if EQ_MAP: return
    url = "https://" + "assets." + "upstox" + ".com/market-quote/instruments/exchange/complete.json.gz"
    try:
        async with httpx.AsyncClient(timeout=20.0) as cl:
            r = await cl.get(url)
            if r.status_code != 200: return
            items = json.loads(gzip.decompress(r.content))
        futs, exps = {}, {}
        for it in items:
            seg, sym = it.get("segment", ""), it.get("trading_symbol", "")
            if seg == "NSE_EQ" and it.get("instrument_type") == "EQ":
                EQ_MAP[sym] = it.get("instrument_key", "")
            elif seg == "NSE_FO" and it.get("instrument_type") == "FUT":
                name, exp = it.get("name", ""), it.get("expiry", 0)
                if name and exp and (name not in futs or exp < futs.get(name, (9e18,))[0]):
                    futs[name] = (exp, it.get("instrument_key", ""))
            elif seg in ("NSE_FO", "BSE_FO") and it.get("instrument_type") in ("CE", "PE"):
                name, exp = it.get("name", ""), it.get("expiry", 0)
                if name in ("NIFTY", "BANKNIFTY", "FINNIFTY", "SENSEX") and exp:
                    if name not in exps or exp < exps.get(name, (9e18,))[0]:
                        d_str = datetime.fromtimestamp(exp / 1000, IST).strftime("%Y-%m-%d")
                        exps[name] = (exp, d_str)
        for k, v in futs.items(): FUT_MAP[k] = v[1]
        for k, v in exps.items(): EXP_MAP[k] = v[1]
    except Exception: pass

async def sync_option_chains(cl, hdr, engine):
    mp = {"NIFTY 50": ("NSE_INDEX|Nifty 50", "NIFTY"), "BANK NIFTY": ("NSE_INDEX|Nifty Bank", "BANKNIFTY"), "FINNIFTY": ("NSE_INDEX|Nifty Fin Service", "FINNIFTY"), "SENSEX": ("BSE_INDEX|SENSEX", "SENSEX")}
    for name, pair in mp.items():
        idx, exp = engine.indices.get(name), EXP_MAP.get(pair[1], "")
        if not idx or not exp: continue
        try:
            r = await cl.get(f"{BASE_API}/option/chain?instrument_key={pair[0]}&expiry_date={exp}", headers=hdr)
            rows = r.json().get("data", ()) if r.status_code == 200 else ()
            spot = idx.get("ltp") or idx.get("prev_close") or 0
            tot_pe, tot_ce, d_pe, d_ce, bars = 0, 0, 0, 0, list()
            for row in rows:
                sp = float(row.get("strike_price") or 0)
                co = row.get("call_options", {}).get("market_data", {})
                po = row.get("put_options", {}).get("market_data", {})
                coi, poi = int(co.get("oi") or 0), int(po.get("oi") or 0)
                tot_ce += coi; tot_pe += poi
                if spot > 0 and abs(sp - spot) / spot > 0.035: continue
                dc = coi - int(co.get("prev_oi") or 0)
                dp = poi - int(po.get("prev_oi") or 0)
                d_ce += dc; d_pe += dp
                bars.append({"strike": int(sp), "net_oi": dp - dc, "ce_chg": dc, "pe_chg": dp})
            if rows:
                idx["pcr"] = round(tot_pe / max(tot_ce, 1), 2) if tot_ce > 0 else 1.0
                idx["delta_pe_oi"], idx["delta_ce_oi"], idx["oi_bars"] = d_pe, d_ce, sorted(bars, key=lambda x: x.get("strike", 0))
        except Exception: continue

async def sync_future_oi(cl, hdr, engine):
    keys, rev = tuple(FUT_MAP.values()), {v: k for k, v in FUT_MAP.items()}
    for i in range(0, len(keys), 80):
        ks = ",".join(keys[i:i + 80])
        try:
            r = await cl.get(f"{BASE_API}/market-quote/quotes?instrument_key={ks}", headers=hdr)
            if r.status_code != 200: continue
            for v in r.json().get("data", {}).values():
                sym = rev.get(v.get("instrument_token", ""), "")
                oi, poi = float(v.get("oi") or 0), float(v.get("prev_oi") or 0)
                if sym in engine.stocks and poi > 0:
                    engine.stocks[sym]["fut_oi_chg"] = round(((oi - poi) / poi) * 100, 2)
        except Exception: continue
