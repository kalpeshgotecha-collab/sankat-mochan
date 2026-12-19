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

    def build_snapshot(self) -> Dict[str, Any]:
        advances, declines, enriched = 0, 0, []
        n50 = self.indices["NIFTY 50"]
        nifty_chg = ((n50["ltp"] - n50["prev_close"]) / max(n50["prev_close"], 1.0)) * 100.0

        for sym, s in self.stocks.items():
            prev_c = max(s["prev_close"], 0.01)
            open_p = max(s["open"], 0.01)
            vwap_p = max(s["vwap"], 0.01)

            chg_pct = ((s["ltp"] - prev_c) / prev_c) * 100.0
            open_chg = ((s["ltp"] - open_p) / open_p) * 100.0
            if chg_pct >= 0:
                advances += 1
            else:
                declines += 1

            vwap_dom = ((s["ltp"] - vwap_p) / vwap_p) * 100.0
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
            boost = (
                s["r_factor"] * 22.0
                + abs(open_chg) * 14.0
                + prox * 20.0
                + (12.0 if s["adx"] > 25 else 0.0)
                + (10.0 if s["vol_15m_accel"] > 1.5 else 0.0)
            )

            b_hi = sum(1 for h in s.get("hist_highs", [s["pdh"]]) if s["ltp"] > h)
            b_lo = sum(1 for l in s.get("hist_lows", [s["pdl"]]) if s["ltp"] < l)
            m_res = s["ltp"] > s.get("major_res", s["pdh"] * 1.005)
            m_sup = s["ltp"] < s.get("major_sup", s["pdl"] * 0.995)

            bo_type, bo_desc, b_days = None, "", 0
            if s["r_factor"] >= 1.3:
                if b_hi >= 1 or m_res:
                    bo_type, b_days = "BULLISH BREAKOUT", b_hi
                    parts = (
                        (["PDH (1D)" if b_hi == 1 else f"{b_hi}D High"] if b_hi >= 1 else [])
                        + (["Major Resistance Break"] if m_res else [])
                        + (["NR7"] if s["is_nr7"] else [])
                    )
                    bo_desc = " + ".join(parts)
                elif b_lo >= 1 or m_sup:
                    bo_type, b_days = "BEARISH BREAKDOWN", b_lo
                    parts = (
                        (["PDL (1D)" if b_lo == 1 else f"{b_lo}D Low"] if b_lo >= 1 else [])
                        + (["Major Support Break"] if m_sup else [])
                        + (["NR7"] if s["is_nr7"] else [])
                    )
                    bo_desc = " + ".join(parts)

            enriched.append({
                "symbol": sym,
                "sector": s["sector"],
                "ltp": s["ltp"],
                "vwap": s["vwap"],
                "chg_pct": round(chg_pct, 2),
                "r_factor": s["r_factor"],
                "fut_oi_chg": s["fut_oi_chg"],
                "bp_score": round(raw_bp * direction, 1),
                "boost_score": round(boost, 1),
                "bo_type": bo_type,
                "bo_desc": bo_desc,
                "broken_days": b_days,
                "is_open_low": abs(s["open"] - s["low"]) / open_p * 100.0 <= 0.10 and chg_pct > 0.5 and s["r_factor"] >= 1.3,
                "is_open_high": abs(s["high"] - s["open"]) / open_p * 100.0 <= 0.10 and chg_pct < -0.5 and s["r_factor"] >= 1.3,
            })

        sec_sum, sec_drill = [], {}
        for sec in SECTOR_STOCKS:
            items = [x for x in enriched if x["sector"] == sec]
            avg = sum(x["bp_score"] for x in items) / max(len(items), 1)
            items.sort(key=lambda x: (x["r_factor"], abs(x["bp_score"])), reverse=True)
            sec_drill[sec] = items
            sec_sum.append({"sector": sec, "score": round(avg, 1), "stock_count": len(items)})

        v_slope = (
            sorted([x for x in sec_sum if x["score"] >= 0], key=lambda x: x["score"], reverse=True)
            + sorted([x for x in sec_sum if x["score"] < 0], key=lambda x: x["score"])
        )

        idx_out = {}
        for name, idx in self.indices.items():
            idx_prev = max(idx["prev_close"], 1.0)
            chg = ((idx["ltp"] - idx_prev) / idx_prev) * 100.0
            pcr = round(idx["delta_pe_oi"] / max(idx["delta_ce_oi"], 1), 2)
            pcr_lbl = (
                "STRONG BULLISH" if pcr > 1.25
                else ("MILD BULLISH" if pcr >= 1.05
                else ("SIDEWAYS" if pcr >= 0.85
                else ("MILD BEARISH" if pcr >= 0.65 else "STRONG BEARISH")))
            )
            sent = int(max(5, min(95, round(
                (advances / max(advances + declines, 1)) * 60
                + 20
                + (12 if idx["ltp"] > idx["vwap"] else -12)
                + (pcr - 1.0) * 35.0
            ))))
            idx_out[name] = {
                "name": name,
                "ltp": idx["ltp"],
                "chg_pct": round(chg, 2),
                "vwap": idx["vwap"],
                "pcr": pcr,
                "pcr_label": pcr_lbl,
                "sentiment": sent,
                "sentiment_badge": "BULLISH" if sent >= 60 else ("BEARISH" if sent <= 40 else "SIDEWAYS"),
                "candles_3m": idx["candles_3m"],
                "candles_5m": idx["candles_5m"],
            }

        return {
            "time": self.last_update_str,
            "total_fno": len(enriched),
            "advances": advances,
            "declines": declines,
            "indices": idx_out,
            "v_slope_sectors": v_slope,
            "sector_drilldown": sec_drill,
            "boost": sorted(enriched, key=lambda x: (x["r_factor"], x["boost_score"]), reverse=True)[:40],
            "beacon": sorted([x for x in enriched if x["bo_type"]], key=lambda x: (x["r_factor"], x["broken_days"]), reverse=True),
            "pulse": {
                "gainers": sorted([x for x in enriched if x["chg_pct"] > 0], key=lambda x: (x["r_factor"], x["chg_pct"]), reverse=True)[:25],
                "losers": sorted([x for x in enriched if x["chg_pct"] < 0], key=lambda x: (-x["r_factor"], x["chg_pct"]))[:25],
                "open_low": sorted([x for x in enriched if x["is_open_low"]], key=lambda x: x["r_factor"], reverse=True)[:20],
                "open_high": sorted([x for x in enriched if x["is_open_high"]], key=lambda x: x["r_factor"], reverse=True)[:20],
            },
        }
