"""Dashboard aggregate statistics."""
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas


def dashboard(db: Session) -> schemas.DashboardOut:
    total_courses = db.query(func.count(models.Course.id)).scalar() or 0
    total_chapters = db.query(func.count(models.Chapter.id)).scalar() or 0
    total_lines = db.query(func.count(models.Line.id)).scalar() or 0
    total_moves = db.query(func.count(models.Move.id)).scalar() or 0

    total_attempts = db.query(func.count(models.TrainingLog.id)).scalar() or 0
    correct_attempts = (
        db.query(func.count(models.TrainingLog.id))
        .filter(models.TrainingLog.correct.is_(True))
        .scalar()
        or 0
    )
    accuracy = round(correct_attempts / total_attempts * 100.0, 1) if total_attempts else 0.0

    last = (
        db.query(models.TrainingSession)
        .order_by(models.TrainingSession.created_at.desc(), models.TrainingSession.id.desc())
        .first()
    )
    last_mistakes = last_mastered = 0
    last_summary = None
    if last is not None:
        last_mistakes = (
            db.query(func.count(models.SessionMistake.id))
            .filter(models.SessionMistake.session_id == last.id)
            .scalar()
            or 0
        )
        last_mastered = (
            db.query(func.count(models.SessionMistake.id))
            .filter(
                models.SessionMistake.session_id == last.id,
                models.SessionMistake.mastered.is_(True),
            )
            .scalar()
            or 0
        )
        line = db.get(models.Line, last.line_id)
        last_summary = schemas.SessionSummaryOut(
            id=last.id,
            line_id=last.line_id,
            line_name=(line.name if line else None),
            side=last.side,
            mode=last.mode,
            status=last.status,
            rounds_completed=last.rounds_completed,
            target_rounds=last.target_rounds,
            created_at=last.created_at,
        )

    return schemas.DashboardOut(
        total_courses=total_courses,
        total_chapters=total_chapters,
        total_lines=total_lines,
        total_moves=total_moves,
        total_attempts=total_attempts,
        accuracy=accuracy,
        last_session_mistakes=last_mistakes,
        last_session_mastered=last_mastered,
        last_session=last_summary,
    )
