from typing import Dict, Any
from market_data import SECTOR_STOCKS, INDEX_CONFIG

def init_market_state():
    stocks: Dict[str, Dict[str, Any]] = {}
    indices: Dict[str, Dict[str, Any]] = {}

    for sector, symbols in SECTOR_STOCKS.items():
        for sym in symbols:
            if sym in stocks:
                continue
            stocks[sym] = {
                "symbol": sym,
                "sector": sector,
                "prev_close": 0.0,
                "open": 0.0,
                "high": 0.0,
                "low": 0.0,
                "ltp": 0.0,
                "chg_pct": 0.0,
                "vwap": 0.0,
                "volume": 0.0,
                "avg_vol_20d": 0.0,
                "avg_range_20d": 0.0,
                "r_factor": 0.0,
                "fut_oi_chg": 0.0,
                "orb_high": 0.0,
                "orb_low": 0.0,
                "hist_highs": (),
                "hist_lows": (),
                "candles_3m": (),
                "candles_5m": (),
            }

    for idx_name in INDEX_CONFIG:
        indices[idx_name] = {
            "name": idx_name,
            "prev_close": 0.0,
            "open": 0.0,
            "ltp": 0.0,
            "chg_pct": 0.0,
            "vwap": 0.0,
            "pcr": 0.0,
            "fut_oi_chg": 0.0,
            "delta_pe_oi": 0,
            "delta_ce_oi": 0,
            "oi_bars": (),
            "candles_3m": (),
            "candles_5m": (),
        }

    return stocks, indices
