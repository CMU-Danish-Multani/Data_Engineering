"""Run from the repository root: uv run uvicorn main:app --app-dir src --reload."""

from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError

from stock_db.backend.routes import companies, funds, overview, system, rag
from stock_db.backend.rag.service import RagService


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv(Path(__file__).parent / "stock_db/alembic_migration/.env")
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("Set DATABASE_URL in the environment or alembic_migration/.env")
    app.state.engine = create_engine(
        url, pool_pre_ping=True, pool_size=5, max_overflow=5,
        connect_args={"connect_timeout": 5}, hide_parameters=True,
    )
    app.state.rag = RagService()
    try:
        yield
    finally:
        app.state.rag.close()
        app.state.engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(title="Stock Intelligence API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["GET", "POST"], allow_headers=["Accept", "Content-Type"],
    )

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request: Request, exc: SQLAlchemyError):
        # Do not expose credentials, connection strings or database SQL to clients/logs.
        logging.getLogger(__name__).error("Database request failed: %s", type(exc).__name__)
        return JSONResponse(status_code=503, content={"detail": "Database unavailable or schema not ready."})

    for router in (system.router, overview.router, companies.router, funds.router, rag.router):
        app.include_router(router, prefix="/api")
    return app


app = create_app()
