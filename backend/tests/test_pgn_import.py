import pytest
from fastapi import HTTPException

from app import models
from app.services import pgn_import_service, seed_service

MULTI_GAME_PGN = """
[Event "Test Course"]
[White "Line A"]
[Black "Section 1"]

1. d4 Nf6 2. c4 g6 *

[Event "Test Course"]
[White "Line B"]
[Black "Section 1"]

1. d4 d5 2. c4 e6 *

[Event "Test Course"]
[White "Line C"]
[Black "Section 2"]

1. e4 e5 2. Nf3 *
"""


def _make_line(db):
    course = models.Course(name="Test")
    db.add(course)
    db.commit()
    db.refresh(course)
    chapter = models.Chapter(course_id=course.id, name="Ch", order_no=1)
    db.add(chapter)
    db.commit()
    db.refresh(chapter)
    line = models.Line(chapter_id=chapter.id, name="L", order_no=1)
    db.add(line)
    db.commit()
    db.refresh(line)
    return line


def test_import_single_game_into_line(db):
    line = _make_line(db)
    result = pgn_import_service.import_pgn_to_line(db, line.id, seed_service.SEED_PGN)
    assert result.moves_created == 10  # 5 full moves => 10 plies
    assert result.positions_created == 11
    moves = (
        db.query(models.Move)
        .filter(models.Move.line_id == line.id)
        .order_by(models.Move.ply_index)
        .all()
    )
    assert moves[0].san == "d4" and moves[0].uci == "d2d4"


def test_reimport_line_is_idempotent(db):
    line = _make_line(db)
    pgn_import_service.import_pgn_to_line(db, line.id, seed_service.SEED_PGN)
    result = pgn_import_service.import_pgn_to_line(db, line.id, seed_service.SEED_PGN)
    assert result.moves_created == 10
    assert result.positions_created == 0  # positions already existed
    assert db.query(models.Move).filter(models.Move.line_id == line.id).count() == 10


def test_empty_pgn_returns_400(db):
    line = _make_line(db)
    with pytest.raises(HTTPException) as exc:
        pgn_import_service.import_pgn_to_line(db, line.id, "")
    assert exc.value.status_code == 400


def test_multi_game_course_import_builds_hierarchy(db):
    course = models.Course(name="x")
    db.add(course)
    db.commit()
    db.refresh(course)

    result = pgn_import_service.import_pgn_to_course(db, course.id, MULTI_GAME_PGN)
    assert result.games_parsed == 3
    assert result.chapters_created == 2  # Section 1, Section 2
    assert result.lines_created == 3
    assert result.moves_created == 11  # 4 + 4 + 3 plies

    chapters = (
        db.query(models.Chapter)
        .filter(models.Chapter.course_id == course.id)
        .order_by(models.Chapter.order_no)
        .all()
    )
    assert [c.name for c in chapters] == ["Section 1", "Section 2"]
    section1 = chapters[0]
    lines = (
        db.query(models.Line)
        .filter(models.Line.chapter_id == section1.id)
        .order_by(models.Line.order_no)
        .all()
    )
    assert [ln.name for ln in lines] == ["Line A", "Line B"]
