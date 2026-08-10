"""Idempotent sample data: a small King's Indian Defense line."""
from sqlalchemy.orm import Session

from .. import models, schemas
from . import pgn_import_service

SEED_COURSE_NAME = "King's Indian Defense (Sample)"
SEED_CHAPTER_NAME = "Classical Variation"
SEED_LINE_NAME = "Main Line: ...O-O"
SEED_PGN = "1. d4 Nf6 2. c4 g6 3. Nc3 Bg7 4. e4 d6 5. Nf3 O-O"


def seed(db: Session) -> schemas.SeedResponse:
    existing = (
        db.query(models.Course)
        .filter(models.Course.name == SEED_COURSE_NAME)
        .first()
    )
    if existing is not None:
        chapter = (
            db.query(models.Chapter)
            .filter(models.Chapter.course_id == existing.id)
            .order_by(models.Chapter.order_no)
            .first()
        )
        line = (
            db.query(models.Line).filter(models.Line.chapter_id == chapter.id).first()
            if chapter
            else None
        )
        return schemas.SeedResponse(
            created=False,
            course_id=existing.id,
            chapter_id=(chapter.id if chapter else 0),
            line_id=(line.id if line else 0),
            message="Seed data already present.",
        )

    course = models.Course(
        name=SEED_COURSE_NAME,
        description="A tiny sample line so you can try the trainer immediately.",
    )
    db.add(course)
    db.commit()
    db.refresh(course)

    chapter = models.Chapter(course_id=course.id, name=SEED_CHAPTER_NAME, order_no=1)
    db.add(chapter)
    db.commit()
    db.refresh(chapter)

    line = models.Line(chapter_id=chapter.id, name=SEED_LINE_NAME, order_no=1)
    db.add(line)
    db.commit()
    db.refresh(line)

    pgn_import_service.import_pgn_to_line(db, line.id, SEED_PGN)

    return schemas.SeedResponse(
        created=True,
        course_id=course.id,
        chapter_id=chapter.id,
        line_id=line.id,
        message="Seed course created and sample line imported.",
    )
