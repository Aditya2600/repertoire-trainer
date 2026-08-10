"""Stockfish-backed position analysis.

The engine subprocess is expensive to start, so we open it lazily once and reuse
it across requests. ``chess.engine.SimpleEngine`` is not safe for concurrent
``analyse`` calls, so a module-level lock serializes access (FastAPI runs sync
endpoints in a threadpool, so two requests can otherwise overlap).
"""
from __future__ import annotations

import threading

import chess
import chess.engine

from .. import config
from . import chess_service

_engine: chess.engine.SimpleEngine | None = None
_lock = threading.Lock()


class EngineUnavailable(RuntimeError):
    """Raised when the Stockfish binary can't be found or launched."""


def _get_engine() -> chess.engine.SimpleEngine:
    global _engine
    if _engine is None:
        try:
            _engine = chess.engine.SimpleEngine.popen_uci(config.STOCKFISH_PATH)
        except FileNotFoundError as exc:
            raise EngineUnavailable(
                f"Stockfish binary not found at {config.STOCKFISH_PATH!r}. "
                "Install it (brew install stockfish) or set STOCKFISH_PATH."
            ) from exc
        _engine.configure(
            {"Threads": config.STOCKFISH_THREADS, "Hash": config.STOCKFISH_HASH_MB}
        )
    return _engine


def _resolve_fen(fen: str) -> str:
    fen = (fen or "").strip()
    if fen in ("", "start", "startpos"):
        return chess_service.STARTING_FEN
    return fen


def _build_result(board: chess.Board, info: dict, fallback_depth: int) -> dict | None:
    """Turn one engine ``info`` dict into our API result shape.

    Scores are reported from White's point of view: ``score_cp`` is centipawns
    (positive = White better) or ``None`` when forced mate is found, in which case
    ``mate_in`` is the signed distance (positive = White mates). Returns ``None``
    for info lines that carry no score yet (e.g. early "currmove" updates).
    """
    score = info.get("score")
    if score is None:
        return None
    pov = score.white()
    score_cp = pov.score()  # None on mate
    mate_in = pov.mate()  # None when not mate

    pv_moves = info.get("pv", []) or []
    pv_san: list[str] = []
    pv_uci: list[str] = []
    walk = board.copy()
    for mv in pv_moves:
        pv_san.append(walk.san(mv))
        pv_uci.append(mv.uci())
        walk.push(mv)

    best = pv_moves[0] if pv_moves else None
    if mate_in is not None:
        eval_text = f"M{mate_in}" if mate_in > 0 else f"-M{abs(mate_in)}"
    else:
        eval_text = f"{(score_cp or 0) / 100:+.2f}"

    return {
        "fen": board.fen(),
        "depth": info.get("depth", fallback_depth),
        "bestmove_uci": best.uci() if best else None,
        "bestmove_san": pv_san[0] if pv_san else None,
        "pv_san": pv_san,
        "pv_uci": pv_uci,
        "score_cp": score_cp,
        "mate_in": mate_in,
        "eval_text": eval_text,
    }


def analyse(fen: str, depth: int | None = None) -> dict:
    """One-shot: analyse ``fen`` to a fixed depth and return a single result."""
    fen = _resolve_fen(fen)
    try:
        board = chess.Board(fen)
    except ValueError as exc:
        raise ValueError(f"invalid FEN: {fen!r}") from exc

    limit = chess.engine.Limit(depth=depth or config.STOCKFISH_DEPTH)
    with _lock:
        engine = _get_engine()
        info = engine.analyse(board, limit)

    result = _build_result(board, info, limit.depth)
    if result is None:
        raise ValueError("engine returned no score for this position")
    return result


def stream_analyse(fen: str, should_stop: threading.Event):
    """Run *infinite* analysis (`go infinite`), yielding a fresh result dict each
    time the engine reports a deeper/updated line. Runs until ``should_stop`` is
    set (the client disconnected / pressed Stop), then stops the engine cleanly.

    Like ``analyse`` this holds the shared engine lock for its duration, so only
    one analysis runs at a time — fine for a single-user local trainer.
    """
    fen = _resolve_fen(fen)
    try:
        board = chess.Board(fen)
    except ValueError as exc:
        raise ValueError(f"invalid FEN: {fen!r}") from exc

    with _lock:
        engine = _get_engine()
        with engine.analysis(board) as analysis:  # no Limit => infinite search
            for info in analysis:
                if should_stop.is_set():
                    break
                result = _build_result(board, info, info.get("depth", 0))
                if result is not None and result["pv_uci"]:
                    yield result
                if should_stop.is_set():
                    break


def shutdown() -> None:
    """Cleanly stop the engine subprocess (called on app shutdown)."""
    global _engine
    with _lock:
        if _engine is not None:
            try:
                _engine.quit()
            finally:
                _engine = None
