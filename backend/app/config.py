"""Application configuration loaded from environment / .env file."""
import os

from dotenv import load_dotenv

load_dotenv()

# Default to the Dockerized Postgres; switch to sqlite:///./chess.db via .env for zero setup.
DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://chess:chess@localhost:5432/chess",
)

CORS_ORIGINS: list[str] = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

# Path to the Stockfish UCI binary used by the analysis endpoint. Defaults to
# the Homebrew location on Apple Silicon; override via .env if installed elsewhere.
STOCKFISH_PATH: str = os.getenv("STOCKFISH_PATH", "/opt/homebrew/bin/stockfish")
# Engine strength settings. Threads default to every core and the hash to a
# desktop-GUI-sized table so analysis matches a standalone Stockfish app; both
# stay env-overridable. STOCKFISH_DEPTH is only the *one-shot* POST /analysis
# fallback — the live /analysis/stream endpoint runs uncapped (`go infinite`).
STOCKFISH_DEPTH: int = int(os.getenv("STOCKFISH_DEPTH", "20"))
STOCKFISH_THREADS: int = int(os.getenv("STOCKFISH_THREADS", str(max(1, os.cpu_count() or 1))))
STOCKFISH_HASH_MB: int = int(os.getenv("STOCKFISH_HASH_MB", "256"))
