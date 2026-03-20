"""
Lynn's local API server.
Runs in the background.
Desktop Clippy connects to this for real responses.
FastAPI on port 7842.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import threading

from src.agents.lynn import Lynn


# ── Globals ───────────────────────────────────────────────
lynn = None


# ── Lifespan ──────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    global lynn
    print("🦊 Lynn is waking up...")
    lynn = Lynn()
    print("🦊 Lynn is online.")
    yield
    print("🦊 Lynn is shutting down.")


# ── App ───────────────────────────────────────────────────
app = FastAPI(
    title    = "Lynn API",
    version  = "1.0.0",
    lifespan = lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins  = ["*"],
    allow_methods  = ["*"],
    allow_headers  = ["*"],
)


# ── Models ────────────────────────────────────────────────
class Message(BaseModel):
    text: str


class StatusResponse(BaseModel):
    online:   bool
    name:     str
    memories: int
    model:    str


# ── Routes ────────────────────────────────────────────────
@app.get("/")
async def root():
    return {"status": "Lynn API running", "port": 7842}


@app.get("/status", response_model=StatusResponse)
async def status():
    if not lynn:
        return StatusResponse(
            online   = False,
            name     = "Lynn",
            memories = 0,
            model    = "loading"
        )
    s = lynn.status()
    return StatusResponse(
        online   = True,
        name     = s["name"],
        memories = s["memories"],
        model    = s["model"]
    )


@app.post("/chat")
async def chat(message: Message):
    if not lynn:
        return {
            "reply": "Still waking up — give me a second."
        }
    try:
        reply = lynn.think(message.text)
        return {"reply": reply}
    except Exception as e:
        return {
            "reply": f"Hit a snag — {str(e)[:100]}"
        }


@app.get("/memories")
async def memories():
    if not lynn:
        return {"count": 0}
    return {
        "count":    lynn.memory.count(),
        "projects": lynn.memory.count_by_project()
    }


@app.get("/files")
async def files():
    if not lynn:
        return {"files": []}
    from src.utils.file_tools import list_output_files
    return {"files": list_output_files()}


@app.delete("/memory/clear")
async def clear_memory():
    """Clear all memories — use with caution"""
    return {
        "status": "not implemented — "
                  "delete data/memory folder manually"
    }


# ── Runner ────────────────────────────────────────────────
def start_api(host: str = "127.0.0.1", port: int = 7842):
    """Start the API server"""
    uvicorn.run(
        app,
        host      = host,
        port      = port,
        log_level = "warning"
    )


def start_api_thread() -> threading.Thread:
    """Launch API in daemon thread"""
    t = threading.Thread(
        target = start_api,
        daemon = True
    )
    t.start()
    return t


# ── Entry Point ───────────────────────────────────────────
if __name__ == "__main__":
    print("Starting Lynn API on http://127.0.0.1:7842")
    print("Press Ctrl+C to stop.")
    start_api()