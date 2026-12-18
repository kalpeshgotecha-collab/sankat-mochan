import random
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any
from market_data import SECTOR_STOCKS, BASE_PRICES, INDEX_CONFIG

IST = timezone(timedelta(hours=5, minutes=30))

def generate_candles(open_p: float, close_p: float, count: int, tf_min: int) -> List[Dict[str, Any]]:
    candles = []
    now = datetime.now(IST).replace(second=0, microsecond=0)
    cur = open_p
    step_drift = (close_p - open_p) / max(count, 1)
    cum_pv = 0.0
    cum_v = 0.0
    for i in range(count):
        t_dt = now - timedelta(minutes=(count - i) * tf_min)
        o = round(cur, 2)
        c = round(o + step_drift + random.uniform(-0.0015, 0.0015) * open_p, 2)
        if i == count - 1:
            c = close_p
        h = round(max(o, c) + abs(random.uniform(0.0003, 0.0012) * open_p), 2)
        l = round(min(o, c) - abs(random.uniform(0.0003, 0.0012) * open_p), 2)
        vol = random.randint(15000, 95000)
        cum_pv += ((h + l + c) / 3.0) * vol
        cum_v += vol
        net_oi = int((c - o) * random.uniform(800, 2500) + random.uniform(-12000, 15000))
        candles.append({
            "time": t_dt.strftime("%H:%M"),
            "open": o,
            "high": h,
            "low": l,
            "close": c,
            "vwap": round(cum_pv / cum_v, 2),
            "net_oi": net_oi,
        })
        cur = c
    return candles

def init_market_state():
    random.seed(42)
    stocks: Dict[str, Dict[str, Any]] = {}
    indices: Dict[str, Dict[str, Any]] = {}

    for sector, symbols in SECTOR_STOCKS.items():
        for sym in symbols:
            if sym in stocks:
                continue
            base = BASE_PRICES.get(sym, round(random.uniform(350, 4500), 2))
            if sector in ["Consumer Durables", "Auto", "IT", "Infra"]:
                bias = random.uniform(0.4, 2.9)
            elif sector in ["Metal", "Realty", "PSU Bank"]:
                bias = random.uniform(-2.6, 0.3)
            else:
                bias = random.uniform(-1.8, 2.1)

            open_p = round(base * (1 + random.uniform(-0.002, 0.002)), 2)
            ltp = round(open_p * (1 + bias / 100.0), 2)
            high_p = round(max(open_p, ltp) * (1 + random.uniform(0.0002, 0.004)), 2)
            low_p = round(min(open_p, ltp) * (1 - random.uniform(0.0002, 0.004)), 2)

            if sym in ["TVSMOTOR", "DIXON", "HAL", "TRENT", "M&M"]:
                low_p = round(open_p * 0.9996, 2)
            elif sym in ["TATASTEEL", "BAJFINANCE", "TECHM", "DLF"]:
                high_p = round(open_p * 1.0004, 2)

            vwap = round((open_p + high_p + low_p + ltp) / 4.0, 2)
            r_factor = round(random.uniform(1.3, 3.6) if abs(bias) > 1.2 else random.uniform(0.8, 1.8), 2)
            fut_oi_chg = round(bias * random.uniform(1.8, 4.2), 2)
            adx = round(random.uniform(18, 38), 1)
            vol_15m_accel = round(r_factor * random.uniform(0.85, 1.25), 2)
            pdh = round(base * 1.011, 2)
            pdl = round(base * 0.989, 2)
            major_res = round(base * 1.018, 2)
            major_sup = round(base * 0.982, 2)
            is_nr7 = sym in ["HAL", "DIXON", "COFORGE", "VEDL", "OBEROIRLTY", "VOLTAS"]

            hist_highs = [round(base * (1 + random.uniform(0.005, 0.025)), 2) for _ in range(10)]
            hist_lows = [round(base * (1 - random.uniform(0.005, 0.025)), 2) for _ in range(10)]
            hist_highs[0] = pdh
            hist_lows[0] = pdl

            if sym in ["TVSMOTOR", "DIXON", "HAL", "TRENT", "BEL"]:
                days_cap = random.choice([2, 3, 5, 7, 10])
                for d_i in range(days_cap):
                    hist_highs[d_i] = round(ltp * 0.994, 2)
                major_res = round(ltp * 0.996, 2)
            elif sym in ["TATASTEEL", "BAJFINANCE", "DLF", "SBIN"]:
                days_cap = random.choice([2, 4, 6, 8])
                for d_i in range(days_cap):
                    hist_lows[d_i] = round(ltp * 1.006, 2)
                major_sup = round(ltp * 1.004, 2)

            stocks[sym] = {
                "symbol": sym,
                "sector": sector,
                "prev_close": base,
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "ltp": ltp,
                "vwap": vwap,
                "r_factor": r_factor,
                "fut_oi_chg": fut_oi_chg,
                "adx": adx,
                "vol_15m_accel": vol_15m_accel,
                "pdh": pdh,
                "pdl": pdl,
                "major_res": major_res,
                "major_sup": major_sup,
                "hist_highs": hist_highs,
                "hist_lows": hist_lows,
                "is_nr7": is_nr7,
                "candles_3m": generate_candles(open_p, ltp, 45, 3),
                "candles_5m": generate_candles(open_p, ltp, 35, 5),
            }

    for idx_name, cfg in INDEX_CONFIG.items():
        base = cfg["base"]
        open_p = round(base * 1.001, 2)
        ltp = round(base * 1.0068, 2) if idx_name in ["NIFTY 50", "FINNIFTY"] else round(base * 1.0042, 2)
        indices[idx_name] = {
            "name": idx_name,
            "prev_close": base,
            "open": open_p,
            "ltp": ltp,
            "vwap": round((open_p + ltp) / 2.0, 2),
            "delta_pe_oi": 4850000,
            "delta_ce_oi": 3780000,
            "candles_3m": generate_candles(open_p, ltp, 50, 3),
            "candles_5m": generate_candles(open_p, ltp, 35, 5),
        }

    return stocks, indices
