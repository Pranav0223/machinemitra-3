"""MachineMitra API. Starts with no keys: `uvicorn app.main:app`."""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .api.routes import router
from .database import init_db
from .seed import seed


def ensure_sample_docs() -> None:
    if not (config.DOCS_DIR / "CNC-01_manual_revC.pdf").exists():
        from scripts.make_sample_pdfs import main as make
        make(config.DOCS_DIR)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_sample_docs()
    init_db()
    seed()
    status = config.provider_status()
    print("MachineMitra providers:", status)
    yield


app = FastAPI(title="MachineMitra", version="0.1.0", lifespan=lifespan,
              description="Voice-first fault guidance and handover for small factories (prototype, demo data).")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("MM_CORS", "*").split(","),
                   allow_methods=["*"], allow_headers=["*"])
app.include_router(router)

# Serve the built frontend when present (single-container deployments).
STATIC = Path(os.getenv("MM_STATIC_DIR", config.BASE_DIR / "static"))
if STATIC.exists():
    app.mount("/assets", StaticFiles(directory=STATIC / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        f = STATIC / path
        return FileResponse(f if f.is_file() else STATIC / "index.html")
