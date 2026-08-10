"""PGN import.

Two entry points:

* ``import_pgn_to_course`` — a multi-game PGN (e.g. a Chessable export). Each
  game becomes a Line; games are grouped into Chapters by their ``[Black]``
  section header. Positions are de-duplicated globally by ``fen_key`` and a
  per-import cache avoids repeated lookups across hundreds of games.
* ``import_pgn_to_line`` — a single game replacing one line's moves.

MVP imports each game's *mainline* only (the sample course has no embedded
``( )`` variations).
"""
import io

import chess
import chess.pgn
from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..models import utcnow
from . import chess_service


def _parse_games(pgn_text: str) -> list[chess.pgn.Game]:
    stream = io.StringIO(pgn_text or "")
    games: list[chess.pgn.Game] = []
    while True:
        game = chess.pgn.read_game(stream)
        if game is None:
            break
        games.append(game)
    return games


def _chapter_label(game: chess.pgn.Game) -> str:
    headers = game.headers
    section = headers.get("Black", "").strip()
    if section and section not in ("?", "-"):
        return section[:255]
    event = headers.get("Event", "").strip()
    return (event or "Imported Lines")[:255]


def _line_label(game: chess.pgn.Game, idx: int) -> str:
    headers = game.headers
    name = headers.get("White", "").strip()
    if name and name not in ("?", "-"):
        return name[:255]
    event = headers.get("Event", "").strip()
    rnd = headers.get("Round", "").strip()
    combined = f"{event} {rnd}".strip()
    return combined[:255] if combined else f"Line {idx + 1}"


def _get_or_create_position(
    db: Session, full_fen: str, cache: dict[str, models.Position]
) -> tuple[models.Position, bool]:
    key = chess_service.fen_key(full_fen)
    cached = cache.get(key)
    if cached is not None:
        return cached, False

    position = (
        db.query(models.Position).filter(models.Position.fen_key == key).one_or_none()
    )
    if position is not None:
        cache[key] = position
        return position, False

    position = models.Position(
        fen=full_fen,
        fen_key=key,
        side_to_move=chess_service.side_to_move(full_fen),
    )
    db.add(position)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        position = (
            db.query(models.Position).filter(models.Position.fen_key == key).one()
        )
    cache[key] = position
    return position, True


def import_game(
    db: Session,
    line_id: int,
    game: chess.pgn.Game,
    cache: dict[str, models.Position],
) -> tuple[int, int]:
    """Import a parsed game's mainline into a line. Returns (positions, moves)."""
    board = game.board()  # honors a [FEN] header (exercise lines start mid-game)
    positions_created = 0
    moves_created = 0

    from_position, created = _get_or_create_position(db, board.fen(), cache)
    positions_created += int(created)

    for ply, node in enumerate(game.mainline()):
        move = node.move
        try:
            san = board.san(move)
        except (ValueError, AssertionError) as exc:
            raise HTTPException(
                status_code=400, detail=f"Illegal move in PGN at ply {ply}"
            ) from exc
        uci = move.uci()
        move_number = board.fullmove_number
        board.push(move)

        to_position, created = _get_or_create_position(db, board.fen(), cache)
        positions_created += int(created)

        db.add(
            models.Move(
                line_id=line_id,
                from_position_id=from_position.id,
                to_position_id=to_position.id,
                san=san,
                uci=uci,
                move_number=move_number,
                ply_index=ply,
                comment=(node.comment or None),
                is_mainline=True,
            )
        )
        from_position = to_position
        moves_created += 1

    return positions_created, moves_created


def _next_line_order(db: Session, chapter_id: int) -> int:
    current = (
        db.query(func.coalesce(func.max(models.Line.order_no), 0))
        .filter(models.Line.chapter_id == chapter_id)
        .scalar()
    )
    return int(current or 0) + 1


def _get_or_create_chapter(
    db: Session, course_id: int, name: str, cache: dict[str, models.Chapter]
) -> tuple[models.Chapter, bool]:
    if name in cache:
        return cache[name], False
    chapter = (
        db.query(models.Chapter)
        .filter(models.Chapter.course_id == course_id, models.Chapter.name == name)
        .first()
    )
    if chapter is not None:
        cache[name] = chapter
        return chapter, False
    order = (
        db.query(func.coalesce(func.max(models.Chapter.order_no), 0))
        .filter(models.Chapter.course_id == course_id)
        .scalar()
    )
    chapter = models.Chapter(course_id=course_id, name=name, order_no=int(order or 0) + 1)
    db.add(chapter)
    db.flush()
    cache[name] = chapter
    return chapter, True


def import_pgn_to_course(
    db: Session, course_id: int, pgn_text: str, course_name: str | None = None
) -> schemas.CourseImportResponse:
    course = db.get(models.Course, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    if course_name:
        course.name = course_name

    games = _parse_games(pgn_text)
    if not games:
        raise HTTPException(status_code=400, detail="No games found in PGN")

    position_cache: dict[str, models.Position] = {}
    chapter_cache: dict[str, models.Chapter] = {}
    chapters_created = lines_created = moves_created = positions_created = 0

    for idx, game in enumerate(games):
        try:
            chapter, ch_created = _get_or_create_chapter(
                db, course_id, _chapter_label(game), chapter_cache
            )
            line = models.Line(
                chapter_id=chapter.id,
                name=_line_label(game, idx),
                order_no=_next_line_order(db, chapter.id),
            )
            db.add(line)
            db.flush()
            pc, mc = import_game(db, line.id, game, position_cache)
            db.commit()
        except Exception:
            # Skip a malformed game without aborting the whole import.
            db.rollback()
            position_cache.clear()
            chapter_cache.clear()
            continue
        if ch_created:
            chapters_created += 1
        lines_created += 1
        moves_created += mc
        positions_created += pc

    course.updated_at = utcnow()
    db.commit()

    return schemas.CourseImportResponse(
        course_id=course_id,
        games_parsed=len(games),
        chapters_created=chapters_created,
        lines_created=lines_created,
        moves_created=moves_created,
        positions_created=positions_created,
    )


def import_pgn_to_line(
    db: Session, line_id: int, pgn_text: str
) -> schemas.LineImportResponse:
    line = db.get(models.Line, line_id)
    if line is None:
        raise HTTPException(status_code=404, detail="Line not found")

    games = _parse_games(pgn_text)
    if not games or games[0].next() is None:
        raise HTTPException(status_code=400, detail="PGN contains no moves")

    db.query(models.Move).filter(models.Move.line_id == line_id).delete(
        synchronize_session=False
    )
    db.flush()
    try:
        positions_created, moves_created = import_game(db, line_id, games[0], {})
    except HTTPException:
        db.rollback()
        raise
    db.commit()
    return schemas.LineImportResponse(
        line_id=line_id,
        positions_created=positions_created,
        moves_created=moves_created,
    )
