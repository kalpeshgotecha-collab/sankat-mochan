from typing import Dict, Tuple

SECTOR_STOCKS: Dict[str, Tuple[str, ...]] = {
    "Consumer Durables": (
        "DIXON", "TITAN", "HAVELLS", "VOLTAS", "CROMPTON",
        "BLUESTARCO", "AMBER", "KAJARIACER", "PGEL", "KALYANKJIL", "VMM"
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
        "HEROMOTOCO", "EICHERMOT", "BHARATFORG", "ASHOKLEY", "MOTHERSON",
        "BALKRISIND", "APOLLOTYRE", "EXIDEIND", "BOSCHLTD", "SONACOMS",
        "TIINDIA", "HYUNDAI", "UNOMINDA", "FORCEMOT", "ATHERENERG"
    ),
    "Bank": (
        "HDFCBANK", "ICICIBANK", "AXISBANK", "KOTAKBANK", "INDUSINDBK",
        "FEDERALBNK", "IDFCFIRSTB", "BANDHANBNK", "AUBANK", "RBLBANK",
        "CUB", "YESBANK", "KARURVYSYA"
    ),
    "PSU Bank": (
        "SBIN", "BANKBARODA", "PNB", "CANBK",
        "UNIONBANK", "INDIANB", "BANKINDIA", "MAHABANK"
    ),
    "Fin Service": (
        "BAJFINANCE", "BAJAJFINSV", "CHOLAFIN", "SHRIRAMFIN", "MUTHOOTFIN",
        "SBILIFE", "HDFCLIFE", "ICICIPRULI", "ICICIGI", "RECLTD", "PFC",
        "JIOFIN", "ABCAPITAL", "LTF", "MANAPPURAM", "LICHSGFIN", "SBICARD",
        "HDFCAMC", "BSE", "MCX", "CDSL", "ANGELONE", "360ONE", "CAMS",
        "CANFINHOME", "KFINTECH", "MFSL", "MOTILALOFS", "NAM-INDIA", "PNBHOUSING",
        "BAJAJHLDNG"
    ),
    "IT": (
        "INFY", "TCS", "HCLTECH", "WIPRO", "TECHM", "LTIM", "COFORGE",
        "PERSISTENT", "MPHASIS", "KPITTECH", "TATAELXSI", "OFSS", "LTTS",
        "CYIENT", "FSL", "INTELLECT", "TATATECH", "SAGILITY"
    ),
    "Pharma": (
        "SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "LUPIN", "AUROPHARMA",
        "TORNTPHARM", "ALKEM", "BIOCON", "GLENMARK", "LAURUSLABS", "ZYDUSLIFE",
        "APOLLOHOSP", "MAXHEALTH", "FORTIS", "GRANULES", "ABBOTINDIA", "MANKIND"
    ),
    "FMCG": (
        "ITC", "HINDUNILVR", "NESTLEIND", "BRITANNIA", "TATACONSUM", "VBL",
        "GODREJCP", "DABUR", "MARICO", "COLPAL", "UNITDSPR", "DMART", "TRENT",
        "PAGEIND", "JUBLFOOD", "PATANJALI", "GODFRYPHLP", "BALRAMCHIN", "RADICO"
    ),
    "Energy": (
        "NTPC", "POWERGRID", "TATAPOWER", "ADANIGREEN", "ADANIENSOL",
        "JSWENERGY", "NHPC", "SJVN", "CESC", "TORNTPOWER", "IEX", "IREDA",
        "ADANIPOWER", "COALINDIA", "INOXWIND", "SUZLON", "PREMIERENE", "WAAREEENER"
    ),
    "Oil & Gas": (
        "RELIANCE", "ONGC", "BPCL", "IOC", "HINDPETRO",
        "GAIL", "PETRONET", "OIL", "GSPL"
    ),
    "Infra": (
        "LT", "ADANIPORTS", "ADANIENT", "HAL", "BEL", "MAZDOCK", "BHEL",
        "ABB", "SIEMENS", "CGPOWER", "CUMMINSIND", "POLYCAB", "KEI", "ASTRAL",
        "SUPREMEIND", "ULTRACEMCO", "AMBUJACEM", "SHREECEM", "GRASIM",
        "DALBHARAT", "IRCTC", "RVNL", "IRFC", "CONCOR", "INDHOTEL", "INDIGO",
        "GMRAIRPORT", "BDL", "COCHINSHIP", "DATAPATTNS", "KAYNES", "SOLARINDS",
        "BHARTIARTL", "INDUSTOWER", "TATACOMM", "SYRMA", "GEVT&D"
    ),
    "Media & Digital": (
        "NAUKRI", "ETERNAL", "PAYTM", "POLICYBZR",
        "DELHIVERY", "INDIAMART", "NYKAA", "SWIGGY"
    ),
    "Chemicals & Paints": (
        "PIDILITIND", "ASIANPAINT", "SRF", "PIIND", "UPL",
        "TATACHEM", "COROMANDEL", "AARTIIND", "ATUL", "NAVINFLUOR"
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
