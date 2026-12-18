import random
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any
from market_data import SECTOR_STOCKS
from engine_init import init_market_state

IST = timezone(timedelta(hours=5, minutes=30))

class MarketEngine:
    def __init__(self):
        self.stocks, self.indices = init_market_state()
        self.upstox_connected: bool = False
        self.last_update_str: str = ""

    def simulate_tick(self):
        self.last_update_str = datetime.now(IST).strftime("%H:%M:%S")
        for sym in random.sample(list(self.stocks.keys()), min(32, len(self.stocks))):
            s = self.stocks[sym]
            new_ltp = round(max(5.0, s["ltp"] * (1 + random.uniform(-0.0012, 0.00125))), 2)
            s["ltp"] = new_ltp
            s["high"] = max(s["high"], new_ltp)
            s["low"] = min(s["low"], new_ltp)
            s["vwap"] = round(s["vwap"] * 0.98 + new_ltp * 0.02, 2)
            s["r_factor"] = round(max(0.5, min(5.5, s["r_factor"] + random.uniform(-0.03, 0.035))), 2)
            c3 = s["candles_3m"][-1]
            c3["close"], c3["high"], c3["low"] = new_ltp, max(c3["high"], new_ltp), min(c3["low"], new_ltp)
            s["candles_5m"][-1]["close"] = new_ltp

        for idx in self.indices.values():
            new_ltp = round(idx["ltp"] * (1 + random.uniform(-0.00045, 0.00048)), 2)
            idx["ltp"] = new_ltp
            idx["vwap"] = round(idx["vwap"] * 0.99 + new_ltp * 0.01, 2)
            idx["delta_pe_oi"] = max(500000, idx["delta_pe_oi"] + random.randint(-25000, 32000))
            idx["delta_ce_oi"] = max(500000, idx["delta_ce_oi"] + random.randint(-28000, 26000))
            for tf in ("candles_3m", "candles_5m"):
                c = idx[tf][-1]
                c["close"], c["high"], c["low"] = new_ltp, max(c["high"], new_ltp), min(c["low"], new_ltp)
                c["net_oi"] += random.randint(-4000, 4800)

    def build_snapshot(self) -> Dict[str, Any]:
        advances, declines, enriched = 0, 0, []
        n50 = self.indices["NIFTY 50"]
        nifty_chg = ((n50["ltp"] - n50["prev_close"]) / n50["prev_close"]) * 100.0

        for sym, s in self.stocks.items():
            chg_pct = ((s["ltp"] - s["prev_close"]) / s["prev_close"]) * 100.0
            open_chg = ((s["ltp"] - s["open"]) / s["open"]) * 100.0
            if chg_pct >= 0: advances += 1
            else: declines += 1

            vwap_dom = ((s["ltp"] - s["vwap"]) / s["vwap"]) * 100.0
            direction = 1 if open_chg >= 0 else -1
            raw_bp = (
                (min(s["r_factor"], 4.0) / 4.0) * 35.0
                + (min(abs(open_chg), 4.0) / 4.0) * 25.0
                + (min(abs(vwap_dom), 2.0) / 2.0) * 15.0
                + (min(abs(s["fut_oi_chg"]), 10.0) / 10.0) * 15.0
                + (min(abs(chg_pct - nifty_chg), 3.0) / 3.0) * 10.0
            )
            day_rng = max(s["high"] - s["low"], 0.05)
            prox = ((s["ltp"] - s["low"]) / day_rng) if direction == 1 else ((s["high"] - s["ltp"]) / day_rng)
            boost = s["r_factor"] * 22.0 + abs(open_chg) * 14.0 + prox * 20.0 + (12.0 if s["adx"] > 25 else 0.0) + (10.0 if s["vol_15m_accel"] > 1.5 else 0.0)

            b_hi = sum(1 for h in s.get("hist_highs", [s["pdh"]]) if s["ltp"] > h)
            b_lo = sum(1 for l in s.get("hist_lows", [s["pdl"]]) if s["ltp"] < l)
            m_res = s["ltp"] > s.get("major_res", s["pdh"] * 1.005)
            m_sup = s["ltp"] < s.get("major_sup", s["pdl"] * 0.995)

            bo_type, bo_desc, b_days = None, "", 0
            if s["r_factor"] >= 1.3:
                if b_hi >= 1 or m_res:
                    bo_type, b_days = "BULLISH BREAKOUT", b_hi
                    parts = (["PDH (1D)" if b_hi == 1 else f"{b_hi}D High"] if b_hi >= 1 else []) + (["Major Resistance Break"] if m_res else []) + (["NR7"] if s["is_nr7"] else [])
                    bo_desc = " + ".join(parts)
                elif b_lo >= 1 or m_sup:
                    bo_type, b_days = "BEARISH BREAKDOWN", b_lo
                    parts = (["PDL (1D)" if b_lo == 1 else f"{b_lo}D Low"] if b_lo >= 1 else []) + (["Major Support Break"] if m_sup else []) + (["NR7"] if s["is_nr7"] else [])
                    bo_desc = " + ".join(parts)

            enriched.append({
                "symbol": sym, "sector": s["sector"], "ltp": s["ltp"], "vwap": s["vwap"],
                "chg_pct": round(chg_pct, 2), "r_factor": s["r_factor"], "fut_oi_chg": s["fut_oi_chg"],
                "bp_score": round(raw_bp * direction, 1), "boost_score": round(boost, 1),
                "bo_type": bo_type, "bo_desc": bo_desc, "broken_days": b_days,
                "is_open_low": abs(s["open"] - s["low"]) / s["open"] * 100.0 <= 0.10 and chg_pct > 0.5 and s["r_factor"] >= 1.3,
                "is_open_high": abs(s["high"] - s["open"]) / s["open"] * 100.0 <= 0.10 and chg_pct < -0.5 and s["r_factor"] >= 1.3,
            })

        sec_sum, sec_drill = [], {}
        for sec in SECTOR_STOCKS:
            items = [x for x in enriched if x["sector"] == sec]
            avg = sum(x["bp_score"] for x in items) / max(len(items), 1)
            items.sort(key=lambda x: x["bp_score"], reverse=(avg >= 0))
            sec_drill[sec] = items
            sec_sum.append({"sector": sec, "score": round(avg, 1), "stock_count": len(items)})

        v_slope = sorted([x for x in sec_sum if x["score"] >= 0], key=lambda x: x["score"], reverse=True) + sorted([x for x in sec_sum if x["score"] < 0], key=lambda x: x["score"])

        idx_out = {}
        for name, idx in self.indices.items():
            chg = ((idx["ltp"] - idx["prev_close"]) / idx["prev_close"]) * 100.0
            pcr = round(idx["delta_pe_oi"] / max(idx["delta_ce_oi"], 1), 2)
            pcr_lbl = "STRONG BULLISH" if pcr > 1.25 else ("MILD BULLISH" if pcr >= 1.05 else ("SIDEWAYS" if pcr >= 0.85 else ("MILD BEARISH" if pcr >= 0.65 else "STRONG BEARISH")))
            sent = int(max(5, min(95, round((advances / max(advances + declines, 1)) * 60 + 20 + (12 if idx["ltp"] > idx["vwap"] else -12) + (pcr - 1.0) * 35.0))))
            idx_out[name] = {
                "name": name, "ltp": idx["ltp"], "chg_pct": round(chg, 2), "vwap": idx["vwap"],
                "pcr": pcr, "pcr_label": pcr_lbl, "sentiment": sent,
                "sentiment_badge": "BULLISH" if sent >= 60 else ("BEARISH" if sent <= 40 else "SIDEWAYS"),
                "candles_3m": idx["candles_3m"], "candles_5m": idx["candles_5m"],
            }

        return {
            "time": self.last_update_str, "total_fno": len(enriched), "advances": advances, "declines": declines,
            "indices": idx_out, "v_slope_sectors": v_slope, "sector_drilldown": sec_drill,
            "boost": sorted(enriched, key=lambda x: x["boost_score"], reverse=True)[:40],
            "beacon": sorted([x for x in enriched if x["bo_type"]], key=lambda x: (x["broken_days"], x["r_factor"]), reverse=True),
            "pulse": {
                "gainers": sorted([x for x in enriched if x["chg_pct"] > 0], key=lambda x: x["chg_pct"], reverse=True)[:25],
                "losers": sorted([x for x in enriched if x["chg_pct"] < 0], key=lambda x: x["chg_pct"])[:25],
                "open_low": sorted([x for x in enriched if x["is_open_low"]], key=lambda x: x["r_factor"], reverse=True)[:20],
                "open_high": sorted([x for x in enriched if x["is_open_high"]], key=lambda x: x["r_factor"], reverse=True)[:20],
            },
        }
