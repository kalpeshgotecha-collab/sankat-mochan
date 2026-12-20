import os
import json
import asyncio
import urllib.request
from typing import List
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from engine import MarketEngine
import upstox_live

app = FastAPI(title="Sankat Mochan NSE F&O Pro Terminal")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

engine = MarketEngine()

class ConnectionManager:
    def __init__(self):
        self.active: List[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, message: str):
        for ws in list(self.active):
            try:
                await ws.send_text(message)
            except Exception:
                self.disconnect(ws)

manager = ConnectionManager()

@app.api_route("/ping", methods=["GET", "HEAD"])
async def ping():
    return JSONResponse({"status": "awake", "service": "Sankat Mochan"})

@app.get("/auth/login")
async def login():
    if not upstox_live.UPSTOX_API_KEY or not upstox_live.UPSTOX_REDIRECT_URI:
        return JSONResponse({"error": "Render Environment માં UPSTOX_API_KEY અને UPSTOX_REDIRECT_URI ઉમેરો."}, status_code=400)
    return RedirectResponse(url=upstox_live.get_login_url())

@app.get("/auth/callback")
async def callback(code: str = ""):
    if not code:
        return JSONResponse({"error": "Login code મળ્યો નથી."}, status_code=400)
    token = await upstox_live.exchange_code_for_token(code)
    if token:
        upstox_live.ACCESS_TOKEN = token
        engine.upstox_connected = True
        return RedirectResponse(url="/?login=success")
    return JSONResponse({"error": "Upstox Token મેળવવામાં ભૂલ આવી."}, status_code=400)

@app.get("/api/auth/status")
async def auth_status():
    is_logged_in = bool(upstox_live.ACCESS_TOKEN) or engine.upstox_connected
    return JSONResponse({"connected": is_logged_in})

async def market_loop():
    while True:
        live_ok = await upstox_live.sync_live_quotes(engine)
        if live_ok:
            engine.upstox_connected = True
            if manager.active:
                await manager.broadcast(json.dumps(engine.build_snapshot()))
        await asyncio.sleep(2.0 if live_ok else 3.0)

async def keep_alive_loop():
    await asyncio.sleep(30)
    render_url = os.environ.get("RENDER_EXTERNAL_URL", "").rstrip("/")
    while True:
        if render_url:
            try:
                await asyncio.to_thread(urllib.request.urlopen, f"{render_url}/ping", timeout=10)
            except Exception:
                pass
        await asyncio.sleep(300)

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(market_loop())
    asyncio.create_task(keep_alive_loop())

@app.get("/", response_class=HTMLResponse)
async def serve_dashboard():
    with open("index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/style.css")
async def serve_css():
    return FileResponse("style.css", media_type="text/css")

@app.get("/charts.js")
async def serve_charts():
    return FileResponse("charts.js", media_type="application/javascript")

@app.get("/app.js")
async def serve_js():
    return FileResponse("app.js", media_type="application/javascript")

@app.get("/api/stock/{symbol}")
async def get_stock_chart(symbol: str):
    s = engine.stocks.get(symbol.upper())
    if not s:
        return JSONResponse({"error": "Not found"}, status_code=404)
    await upstox_live.sync_stock_candles(engine, symbol.upper())
    return JSONResponse({
        "symbol": s["symbol"], "sector": s["sector"],
        "ltp": s["ltp"], "vwap": s["vwap"], "r_factor": s["r_factor"],
        "candles_3m": s["candles_3m"], "candles_5m": s["candles_5m"],
    })

@app.websocket("/ws/live")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        await ws.send_text(json.dumps(engine.build_snapshot()))
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)
