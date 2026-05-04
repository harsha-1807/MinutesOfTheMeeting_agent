from dotenv import load_dotenv
load_dotenv()

import os
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from api.routes.meeting import router as meeting_router

# ── Startup diagnostics ────────────────────────────────────────────────────────
_anthropic_key = os.getenv("ANTHROPIC_API_KEY")
if _anthropic_key:
    print(f"[OK] ANTHROPIC_API_KEY loaded: {_anthropic_key[:8]}...{_anthropic_key[-4:]} (MoM generation)")
else:
    print("[!!] WARNING: ANTHROPIC_API_KEY is NOT set -- MoM generation will fail!")
    print("     Add to backend/.env: ANTHROPIC_API_KEY=sk-ant-...")

_deepgram_key = os.getenv("DEEPGRAM_API_KEY")
if _deepgram_key:
    print(f"[OK] DEEPGRAM_API_KEY loaded: {_deepgram_key[:8]}...{_deepgram_key[-4:]} (transcription)")
else:
    print("[!!] WARNING: DEEPGRAM_API_KEY is NOT set -- transcription will fail!")
    print("     Add to backend/.env: DEEPGRAM_API_KEY=... (free at deepgram.com)")
# ─────────────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="AI MoM Generator API",
    description="Generate structured Minutes of Meeting from audio/video recordings.",
    version="1.0.0",
)

# Extra origins can be added at deploy time without touching code:
#   EXTRA_CORS_ORIGINS=https://yourdomain.com,https://app.yourdomain.com
_extra_origins = [
    o.strip()
    for o in os.getenv("EXTRA_CORS_ORIGINS", "").split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8000",
        *_extra_origins,
    ],
    allow_origin_regex=r"https://(.*\.onrender\.com|.*\.vercel\.app)",  # covers Render + Vercel preview URLs
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(meeting_router)


# ── Global error handlers: always attach CORS header so browser shows the real error ──
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    import traceback
    traceback.print_exc()
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error", "error": str(exc)},
        headers={"Access-Control-Allow-Origin": "*"},
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers={"Access-Control-Allow-Origin": "*"},
    )

@app.get("/health")
def health():
    return {
        "status": "ok",
        "anthropic_key_loaded": bool(os.getenv("ANTHROPIC_API_KEY")),
        "deepgram_key_loaded": bool(os.getenv("DEEPGRAM_API_KEY")),
    }
