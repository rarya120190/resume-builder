"""
app/main.py - FastAPI Application Entry Point

PURPOSE:
    Creates and configures the FastAPI app instance.
    Registers all API routers, CORS middleware, and startup events.

HOW TO RUN:
    From the `backend/` directory:
        uvicorn app.main:app --reload --port 8000

    The API will be available at:
        http://localhost:8000
        http://localhost:8000/docs   ← Interactive Swagger UI
        http://localhost:8000/redoc  ← ReDoc API documentation

CUSTOMIZATION:
    - Add new routers by importing and registering them below
    - Adjust CORS origins in .env → ALLOWED_ORIGINS
    - Add authentication middleware here (e.g., JWT bearer)
    - Add rate limiting middleware (e.g., slowapi)
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import download, generate, upload
from app.config import settings


# ── Lifespan (startup / shutdown) ────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Runs once on startup to create output directories, etc.
    Add DB connection pool initialization here if switching to PostgreSQL.
    """
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.output_path.mkdir(parents=True, exist_ok=True)
    yield
    # cleanup on shutdown (if needed)


# ── App Factory ───────────────────────────────────────────────────────
def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        description=(
            "AI-powered resume and cover letter generator. "
            "Upload your master resume once, then generate tailored documents "
            "for any job description in seconds."
        ),
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # ── CORS ──────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Routers ───────────────────────────────────────────────────────
    app.include_router(upload.router, prefix="/api")
    app.include_router(generate.router, prefix="/api")
    app.include_router(download.router, prefix="/api")

    # ── Health check ──────────────────────────────────────────────────
    @app.get("/health", tags=["Health"])
    async def health_check():
        return {"status": "ok", "app": settings.app_name}

    return app


app = create_app()
