from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..db import get_db
from ..services import pgn_import_service

router = APIRouter(tags=["pgn"])


@router.post(
    "/courses/import-pgn",
    response_model=schemas.CourseImportResponse,
    status_code=status.HTTP_201_CREATED,
)
def import_pgn_new_course(body: schemas.PgnImportRequest, db: Session = Depends(get_db)):
    """Create a new course from a (multi-game) PGN and import it.

    The course name comes from ``courseName`` or the first game's ``[Event]``.
    """
    name = (body.course_name or "").strip()
    if not name:
        games = pgn_import_service._parse_games(body.pgn)
        if games:
            name = games[0].headers.get("Event", "").strip()
        name = name or "Imported Course"
    course = models.Course(name=name)
    db.add(course)
    db.commit()
    db.refresh(course)
    return pgn_import_service.import_pgn_to_course(db, course.id, body.pgn)


@router.post(
    "/courses/{course_id}/import-pgn", response_model=schemas.CourseImportResponse
)
def import_pgn_into_course(
    course_id: int, body: schemas.PgnImportRequest, db: Session = Depends(get_db)
):
    return pgn_import_service.import_pgn_to_course(
        db, course_id, body.pgn, course_name=body.course_name
    )


@router.post("/lines/{line_id}/import-pgn", response_model=schemas.LineImportResponse)
def import_pgn_into_line(
    line_id: int, body: schemas.PgnImportRequest, db: Session = Depends(get_db)
):
    return pgn_import_service.import_pgn_to_line(db, line_id, body.pgn)
