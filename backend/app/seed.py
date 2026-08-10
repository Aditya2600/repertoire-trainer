"""Standalone seed runner.

Run from the ``backend/`` directory with the virtualenv active:

    python -m app.seed
"""
from . import models  # noqa: F401  (register models before create_all)
from .db import Base, SessionLocal, engine
from .services import seed_service


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        result = seed_service.seed(db)
        print(
            f"[seed] {result.message} "
            f"(course_id={result.course_id}, chapter_id={result.chapter_id})"
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
