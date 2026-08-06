"""FastAPI application entry point.

Run locally:  uvicorn app.main:app --reload
OpenAPI docs: http://localhost:8000/docs
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import app as app_package
from app.api.routes import export, health, jobs, papers, structures
from app.core.config import get_settings
from app.db.session import init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title="ChemPaper2Draw API",
        version=app_package.__version__,
        description=(
            "Extract chemical structures from research paper PDFs and convert them "
            "into editable, ChemDraw-compatible formats."
        ),
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api = "/api/v1"
    application.include_router(health.router, prefix=api)
    application.include_router(papers.router, prefix=api)
    application.include_router(structures.router, prefix=api)
    application.include_router(export.router, prefix=api)
    application.include_router(jobs.router, prefix=api)

    # Page renders and structure crops (paths stored relative to data_dir).
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    application.mount("/files", StaticFiles(directory=settings.data_dir), name="files")
    return application


app = create_app()
