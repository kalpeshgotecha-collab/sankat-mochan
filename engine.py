from datetime import datetime, timezone, timedelta
from typing import Dict, Any
from market_data import SECTOR_STOCKS
from engine_init import init_market_state

IST = timezone(timedelta(hours=5, minutes=30))

def _elapsed_ratio() -> float:
    now = datetime.now(IST)
    if now.weekday() >= 5: return 1.0
    mins = (now.hour * 60 + now.minute) - (9 * 60 + 15)
    if mins <= 0 or mins >= 375: return 1.0
    return max(mins / 375.0, 0.04)

def _calc_rfac(s: Dict[str, Any], ratio: float) -> float:
    av, ar = float(s.get("avg_vol_20d") or 0), float(s.get("avg_range_20d") or 0)
    if av <= 0 or ar <= 0: return round(float(s.get("r_factor") or 0), 2)
    v_ratio = (float(s.get("volume") or 0) / ratio) / av
    r_ratio = (float(s.get("high") or 0) - float(s.get("low") or 0)) / ar
    return round(min(v_ratio * 0.65 + r_ratio * 0.35, 9.9), 2)

def _streak(levels, price: float, is_up: bool) -> int:
    cnt = 0
    for lv in levels:
        if lv <= 0: break
        if is_up and price >= lv * 1.0025: cnt += 1
        elif not is_up and price <= lv * 0.9975: cnt += 1
        else: break
    return cnt

class MarketEngine:
    def __init__(self):
        self.stocks, self.indices = init_market_state()
        self.upstox_connected: bool = False
        self.last_update_str: str = ""

    def build_snapshot(self) -> Dict[str, Any]:
        adv, dec, all_s, boost_l, beac_l = 0, 0, list(), list(), list()
        n50, ratio = self.indices.get("NIFTY 50", {}), _elapsed_ratio()
        n_chg = float(n50.get("chg_pct") or (((n50.get("ltp", 0) - n50.get("prev_close", 1)) / max(n50.get("prev_close", 1), 1.0)) * 100.0))
        for sym, s in self.stocks.items():
            ltp, op, hi, lo = float(s.get("ltp") or 0), float(s.get("open") or 0), float(s.get("high") or 0), float(s.get("low") or 0)
            if ltp <= 0 or op <= 0: continue
            pc, vw = float(s.get("prev_close") or 0), max(float(s.get("vwap") or ltp), 0.01)
            valid_op = op > 0 and (abs(ltp - op) / op) <= 0.20
            base = op if valid_op else pc
            chg = float(s.get("chg_pct") or 0) if base <= 0 else ((ltp - base) / base) * 100.0
            ochg = ((ltp - op) / op) * 100.0 if valid_op else chg
            vdom = ((ltp - vw) / vw) * 100.0
            if chg > 0: adv += 1
            elif chg < 0: dec += 1
            rf = _calc_rfac(s, ratio)
            s["r_factor"] = rf
            d = 1 if (ochg > 0 or (ochg == 0 and chg >= 0)) else -1
            rng = max(hi - lo, 0.05)
            prox = ((ltp - lo) / rng) if d == 1 else ((hi - ltp) / rng)
            bp = round(((min(rf, 4.0) / 4.0) * 35 + (min(abs(ochg if ochg != 0 else chg), 4.0) / 4.0) * 25 + (min(abs(vdom), 2.0) / 2.0) * 15 + (min(abs(s.get("fut_oi_chg", 0)), 10.0) / 10.0) * 15 + (min(abs(chg - n_chg), 3.0) / 3.0) * 10) * d, 1)
            b_hi, b_lo = _streak(s.get("hist_highs", ()), ltp, True), _streak(s.get("hist_lows", ()), ltp, False)
            oh, ol = float(s.get("orb_high") or 0), float(s.get("orb_low") or 0)
            orb_u, orb_d = (oh > 0 and ltp >= oh * 1.0015), (ol > 0 and ltp <= ol * 0.9985)
            bo_t, bo_d, b_days = None, "", 0
            if rf >= 1.5 and (b_hi >= 1 or orb_u):
                bo_t, b_days = "BULLISH BREAKOUT", b_hi
                bo_d = ("100D+ Breakout" if b_hi >= 100 else (f"{b_hi}D Breakout" if b_hi >= 1 else "15m ORB High")) + (" + 15m ORB" if b_hi >= 1 and orb_u else "")
            elif rf >= 1.5 and (b_lo >= 1 or orb_d):
                bo_t, b_days = "BEARISH BREAKDOWN", b_lo
                bo_d = ("100D+ Breakdown" if b_lo >= 100 else (f"{b_lo}D Breakdown" if b_lo >= 1 else "15m ORB Low")) + (" + 15m ORB" if b_lo >= 1 and orb_d else "")
            row = {"symbol": sym, "sector": s.get("sector", ""), "arrow": "▲" if d == 1 else "▼", "side": "UP" if d == 1 else "DOWN", "r_factor": rf, "chg_pct": round(chg, 2), "ltp": round(ltp, 2), "vwap": round(vw, 2), "fut_oi_chg": s.get("fut_oi_chg", 0.0), "bp_score": bp, "bo_type": bo_t, "bo_desc": bo_d, "broken_days": b_days, "is_open_low": abs(op - lo) / op * 100.0 <= 0.25, "is_open_high": abs(hi - op) / op * 100.0 <= 0.25}
            all_s.append(row)
            if rf >= 1.5 and prox >= 0.75 and ((d == 1 and ltp >= op and ltp >= vw) or (d == -1 and ltp <= op and ltp <= vw)): boost_l.append(row)
            if bo_t: beac_l.append(row)
        sec_sum, sec_drill = list(), {}
        for sec in SECTOR_STOCKS:
            items = sorted((x for x in all_s if x.get("sector") == sec), key=lambda x: (x.get("r_factor", 0), abs(x.get("chg_pct", 0))), reverse=True)
            sec_drill[sec] = items
            w_sc = sum(x.get("chg_pct", 0) * max(x.get("r_factor", 0), 0.5) for x in items) / max(len(items), 1)
            sec_sum.append({"sector": sec, "score": round(w_sc, 2), "stock_count": len(items)})
        idx_out = {}
        for name, idx in self.indices.items():
            ip, il = float(idx.get("prev_close") or 0), float(idx.get("ltp") or 0)
            ichg = float(idx.get("chg_pct") or 0) if ip <= 0 else ((il - ip) / ip) * 100.0
            raw_pcr = float(idx.get("pcr") or 0)
            if raw_pcr <= 0:
                pe, ce = float(idx.get("delta_pe_oi") or 0), float(idx.get("delta_ce_oi") or 0)
                raw_pcr = round(pe / ce, 2) if (pe > 0 and ce > 0) else 1.0
            pcr = round(max(0.1, min(raw_pcr, 5.0)), 2)
            sent = int(max(5, min(95, round((adv / max(adv + dec, 1)) * 60 + 20 + (12 if il > idx.get("vwap", 0) else -12) + (pcr - 1.0) * 35.0))))
            idx_out[name] = {"name": name, "ltp": round(il, 2), "chg_pct": round(ichg, 2), "vwap": idx.get("vwap", 0), "pcr": pcr, "pcr_label": "STRONG BULLISH" if pcr > 1.25 else ("MILD BULLISH" if pcr >= 1.05 else ("SIDEWAYS" if pcr >= 0.85 else ("MILD BEARISH" if pcr >= 0.65 else "STRONG BEARISH"))), "sentiment": sent, "sentiment_badge": "BULLISH" if sent >= 60 else ("BEARISH" if sent <= 40 else "SIDEWAYS"), "candles_3m": idx.get("candles_3m", ()), "candles_5m": idx.get("candles_5m", ()), "oi_bars": idx.get("oi_bars", ())}
        return {"time": self.last_update_str, "total_fno": len(all_s), "advances": adv, "declines": dec, "indices": idx_out, "v_slope_sectors": sorted(sec_sum, key=lambda x: x.get("score", 0), reverse=True), "sector_drilldown": sec_drill, "boost": sorted(boost_l, key=lambda x: (x.get("r_factor", 0), abs(x.get("chg_pct", 0))), reverse=True), "beacon": sorted(beac_l, key=lambda x: (x.get("broken_days", 0), x.get("r_factor", 0)), reverse=True), "pulse": {"gainers": sorted((x for x in all_s if x.get("chg_pct", 0) > 0), key=lambda x: x.get("chg_pct", 0), reverse=True), "losers": sorted((x for x in all_s if x.get("chg_pct", 0) < 0), key=lambda x: x.get("chg_pct", 0)), "open_low": sorted((x for x in all_s if x.get("is_open_low")), key=lambda x: x.get("chg_pct", 0), reverse=True), "open_high": sorted((x for x in all_s if x.get("is_open_high")), key=lambda x: x.get("chg_pct", 0))}}
