import time
import uuid
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from flagboard.api import admin, auth, evaluate
from flagboard.config import get_settings
from flagboard.db import SessionLocal

settings = get_settings()
STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(title="FlagBoard", version="1.0.0")
app.include_router(auth.router)
app.include_router(evaluate.router)
app.include_router(admin.router)


@app.middleware("http")
async def structured_logging(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
    started = time.perf_counter()
    response: Response | None = None
    try:
        response = await call_next(request)
        return response
    finally:
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        status_code = response.status_code if response is not None else 500
        if response is not None:
            response.headers["x-request-id"] = request_id
        print(
            {
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": status_code,
                "duration_ms": duration_ms,
            },
            flush=True,
        )


@app.get("/health")
def health() -> JSONResponse:
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
        return JSONResponse({"status": "ok"})
    except Exception:
        return JSONResponse({"status": "unavailable"}, status_code=503)


@app.get("/")
def root() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/login")
def login_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "login.html")


@app.get("/audit")
def audit_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "audit.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
