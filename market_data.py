from typing import Dict, List, Tuple

SECTOR_STOCKS: Dict[str, Tuple[str, ...]] = {
    "Consumer Durables": (
        "DIXON", "TITAN", "HAVELLS", "VOLTAS", "CROMPTON",
        "BLUESTARCO", "AMBER", "BATAINDIA", "KAJARIACER", "WHIRLPOOL",
        "PGEL", "KALYANKJIL", "VMM"
    ),
    "Metal": (
        "TATASTEEL", "HINDALCO", "JSWSTEEL", "VEDL", "NATIONALUM",
        "SAIL", "JINDALSTEL", "NMDC", "APLAPOLLO", "HINDCOPPER", "HINDZINC"
    ),
    "Realty": (
        "DLF", "GODREJPROP", "LODHA", "OBEROIRLTY",
        "PRESTIGE", "PHOENIXLTD", "BRIGADE", "SOBHA", "NBCC"
    ),
    "Auto": (
        "TVSMOTOR", "M&M", "TATAMOTORS", "MARUTI", "BAJAJ-AUTO",
        "HEROMOTOCO", "EICHERMOT", "BHARATFORG", "ASHOKLEY",
        "MOTHERSON", "BALKRISIND", "MRF", "APOLLOTYRE",
        "EXIDEIND", "BOSCHLTD", "SONACOMS", "TIINDIA",
        "ESCORTS", "HYUNDAI", "UNOMINDA"
    ),
    "Bank": (
        "HDFCBANK", "ICICIBANK", "AXISBANK", "KOTAKBANK",
        "INDUSINDBK", "FEDERALBNK", "IDFCFIRSTB", "BANDHANBNK",
        "AUBANK", "RBLBANK", "CUB"
    ),
    "PSU Bank": (
        "SBIN", "BANKBARODA", "PNB", "CANBK",
        "UNIONBANK", "INDIANB", "BANKINDIA", "MAHABANK"
    ),
    "Fin Service": (
        "BAJFINANCE", "BAJAJFINSV", "CHOLAFIN", "SHRIRAMFIN",
        "MUTHOOTFIN", "SBILIFE", "HDFCLIFE", "ICICIPRULI",
        "ICICIGI", "RECLTD", "PFC", "JIOFIN", "ABCAPITAL",
        "LTF", "M&MFIN", "MANAPPURAM", "LICHSGFIN", "SBICARD",
        "HDFCAMC", "BSE", "MCX", "CDSL", "ANGELONE",
        "360ONE", "CAMS", "CANFINHOME", "KFINTECH", "MFSL",
        "MOTILALOFS", "NAM-INDIA", "PEL", "PNBHOUSING"
    ),
    "IT": (
        "INFY", "TCS", "HCLTECH", "WIPRO", "TECHM",
        "LTIM", "COFORGE", "PERSISTENT", "MPHASIS", "KPITTECH",
        "TATAELXSI", "OFSS", "LTTS", "CYIENT", "BSOFT",
        "FSL", "INTELLECT", "TATATECH"
    ),
    "Pharma": (
        "SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "LUPIN",
        "AUROPHARMA", "TORNTPHARM", "ALKEM", "BIOCON", "GLENMARK",
        "LAURUSLABS", "ZYDUSLIFE", "APOLLOHOSP", "MAXHEALTH",
        "FORTIS", "SYNGENE", "GRANULES", "IPCALAB",
        "ABBOTINDIA", "LALPATHLAB", "METROPOLIS", "MANKIND"
    ),
    "FMCG": (
        "ITC", "HINDUNILVR", "NESTLEIND", "BRITANNIA", "TATACONSUM",
        "VBL", "GODREJCP", "DABUR", "MARICO", "COLPAL", "UBL",
        "UNITDSPR", "DMART", "TRENT", "PAGEIND", "JUBLFOOD",
        "PATANJALI", "GODFRYPHLP", "BALRAMCHIN"
    ),
    "Energy": (
        "NTPC", "POWERGRID", "TATAPOWER", "ADANIGREEN", "ADANIENSOL",
        "JSWENERGY", "NHPC", "SJVN", "CESC", "TORNTPOWER", "IEX", "IREDA",
        "ADANIPOWER", "COALINDIA", "INOXWIND", "SUZLON", "PREMIERENE"
    ),
    "Oil & Gas": (
        "RELIANCE", "ONGC", "BPCL", "IOC", "HINDPETRO", "GAIL",
        "PETRONET", "IGL", "MGL", "ATGL", "GUJGASLTD", "OIL", "GSPL"
    ),
    "Infra": (
        "LT", "ADANIPORTS", "ADANIENT", "HAL", "BEL", "MAZDOCK",
        "BHEL", "ABB", "SIEMENS", "CGPOWER", "CUMMINSIND", "POLYCAB",
        "KEI", "ASTRAL", "SUPREMEIND", "ULTRACEMCO", "AMBUJACEM",
        "SHREECEM", "ACC", "GRASIM", "DALBHARAT", "JKCEMENT",
        "IRCTC", "RVNL", "IRFC", "CONCOR", "INDHOTEL", "INDIGO", "GMRAIRPORT",
        "BDL", "COCHINSHIP", "DATAPATTNS", "HONAUT", "INDIACEM",
        "KAYNES", "RAMCOCEM", "SOLARINDS", "BHARTIARTL", "INDUSTOWER", "TATACOMM"
    ),
    "Media & Commodities": (
        "ZEEL", "SUNTV", "PVRINOX", "NAUKRI", "ETERNAL", "PAYTM",
        "POLICYBZR", "DELHIVERY", "PIDILITIND", "ASIANPAINT", "BERGEPAINT",
        "SRF", "PIIND", "UPL", "DEEPAKNTR", "NAVINFLUOR",
        "TATACHEM", "CHAMBLFERT", "COROMANDEL", "AARTIIND",
        "ATUL", "GNFC", "INDIAMART", "NYKAA"
    )
}

SYMBOL_ALIAS: Dict[str, str] = {
    "ZOMATO": "ETERNAL", "TATAMOTORS": "TMPV", "PEL": "PIRAMALFIN"
}

INDEX_CONFIG = {
    "NIFTY 50": {"key": "NSE_INDEX|Nifty 50", "step": 50},
    "BANK NIFTY": {"key": "NSE_INDEX|Nifty Bank", "step": 100},
    "FINNIFTY": {"key": "NSE_INDEX|Nifty Fin Service", "step": 50},
    "SENSEX": {"key": "BSE_INDEX|SENSEX", "step": 100},
}
