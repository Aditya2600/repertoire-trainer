"""FastAPI application entrypoint."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (register models before create_all)
from .config import CORS_ORIGINS
from .db import Base, engine
from .routers import analysis, chapters, courses, lines, pgn, seed, stats, training
from .services import analysis_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    # MVP migration strategy: create tables on startup (works on SQLite + Postgres).
    Base.metadata.create_all(bind=engine)
    yield
    # Stop the Stockfish subprocess if the analysis endpoint ever started it.
    analysis_service.shutdown()


app = FastAPI(
    title="Chess Repertoire Trainer",
    version="2.0.0",
    description="A personal Chessable MoveTrainer-style opening repertoire trainer.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (courses, chapters, lines, pgn, training, stats, seed, analysis):
    app.include_router(module.router, prefix="/api")


@app.get("/", tags=["health"])
def health():
    return {"status": "ok", "service": "chess-repertoire-trainer"}
