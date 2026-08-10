"""Import a (possibly large, multi-game) PGN file into a new course.

Run from the ``backend/`` directory with the venv active:

    python -m app.import_pgn_file "../The Unexplored London Heinzel Variation.pgn"
    python -m app.import_pgn_file path/to/course.pgn "My Course Name"
"""
import io
import sys

import chess.pgn

from . import models  # noqa: F401  (register models before create_all)
from .db import Base, SessionLocal, engine
from .services import pgn_import_service


def main() -> None:
    if len(sys.argv) < 2:
        print('usage: python -m app.import_pgn_file <path.pgn> ["Course Name"]')
        raise SystemExit(1)

    path = sys.argv[1]
    course_name = sys.argv[2] if len(sys.argv) > 2 else None

    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()

    if not course_name:
        first = chess.pgn.read_game(io.StringIO(text))
        course_name = (first.headers.get("Event", "").strip() if first else "") or "Imported Course"

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        course = models.Course(name=course_name, description=f"Imported from {path}")
        db.add(course)
        db.commit()
        db.refresh(course)
        result = pgn_import_service.import_pgn_to_course(db, course.id, text)
        print(
            f"[import] '{course_name}' (course_id={course.id}): "
            f"{result.games_parsed} games -> {result.chapters_created} chapters, "
            f"{result.lines_created} lines, {result.moves_created} moves, "
            f"{result.positions_created} new positions"
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
