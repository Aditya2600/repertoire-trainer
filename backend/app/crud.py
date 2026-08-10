"""Database operations for courses, chapters and lines.

Counts (``chapter_count`` / ``line_count`` / ``move_count``) are attached as
transient instance attributes so Pydantic ``from_attributes`` can read them.
"""
from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from . import models, schemas


# ----------------------------- Courses -----------------------------
def _course_counts(db: Session, course: models.Course) -> None:
    course.chapter_count = (
        db.query(func.count(models.Chapter.id))
        .filter(models.Chapter.course_id == course.id)
        .scalar()
        or 0
    )
    course.line_count = (
        db.query(func.count(models.Line.id))
        .join(models.Chapter, models.Line.chapter_id == models.Chapter.id)
        .filter(models.Chapter.course_id == course.id)
        .scalar()
        or 0
    )


def list_courses(db: Session) -> list[models.Course]:
    courses = db.query(models.Course).order_by(models.Course.created_at.desc()).all()
    for course in courses:
        _course_counts(db, course)
    return courses


def get_course(db: Session, course_id: int) -> models.Course:
    course = db.get(models.Course, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    _course_counts(db, course)
    return course


def create_course(db: Session, data: schemas.CourseCreate) -> models.Course:
    course = models.Course(name=data.name, description=data.description)
    db.add(course)
    db.commit()
    db.refresh(course)
    course.chapter_count = 0
    course.line_count = 0
    return course


def update_course(db: Session, course_id: int, data: schemas.CourseUpdate) -> models.Course:
    course = get_course(db, course_id)
    if data.name is not None:
        course.name = data.name
    if data.description is not None:
        course.description = data.description
    db.commit()
    db.refresh(course)
    _course_counts(db, course)
    return course


def delete_course(db: Session, course_id: int) -> None:
    course = db.get(models.Course, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    db.delete(course)
    db.commit()


# ----------------------------- Chapters -----------------------------
def _line_count(db: Session, chapter_id: int) -> int:
    return (
        db.query(func.count(models.Line.id))
        .filter(models.Line.chapter_id == chapter_id)
        .scalar()
        or 0
    )


def list_chapters(db: Session, course_id: int) -> list[models.Chapter]:
    get_course(db, course_id)  # 404 if missing
    chapters = (
        db.query(models.Chapter)
        .filter(models.Chapter.course_id == course_id)
        .order_by(models.Chapter.order_no)
        .all()
    )
    for chapter in chapters:
        chapter.line_count = _line_count(db, chapter.id)
    return chapters


def get_chapter(db: Session, chapter_id: int) -> models.Chapter:
    chapter = db.get(models.Chapter, chapter_id)
    if chapter is None:
        raise HTTPException(status_code=404, detail="Chapter not found")
    chapter.line_count = _line_count(db, chapter.id)
    return chapter


def create_chapter(db: Session, course_id: int, data: schemas.ChapterCreate) -> models.Chapter:
    get_course(db, course_id)
    order_no = data.order_no
    if order_no is None:
        order_no = _next_order(db, models.Chapter, models.Chapter.course_id, course_id)
    chapter = models.Chapter(course_id=course_id, name=data.name, order_no=order_no)
    db.add(chapter)
    db.commit()
    db.refresh(chapter)
    chapter.line_count = 0
    return chapter


def update_chapter(db: Session, chapter_id: int, data: schemas.ChapterUpdate) -> models.Chapter:
    chapter = get_chapter(db, chapter_id)
    if data.name is not None:
        chapter.name = data.name
    if data.order_no is not None:
        chapter.order_no = data.order_no
    db.commit()
    db.refresh(chapter)
    chapter.line_count = _line_count(db, chapter.id)
    return chapter


def delete_chapter(db: Session, chapter_id: int) -> None:
    chapter = db.get(models.Chapter, chapter_id)
    if chapter is None:
        raise HTTPException(status_code=404, detail="Chapter not found")
    db.delete(chapter)
    db.commit()


def chapter_lines(db: Session, chapter_id: int) -> list[models.Line]:
    chapter = get_chapter(db, chapter_id)
    lines = (
        db.query(models.Line)
        .filter(models.Line.chapter_id == chapter.id)
        .order_by(models.Line.order_no)
        .all()
    )
    _attach_move_counts(db, lines)
    _attach_completion(db, lines)
    return lines


# ----------------------------- Lines -----------------------------
def _attach_move_counts(db: Session, lines: list[models.Line]) -> None:
    if not lines:
        return
    ids = [ln.id for ln in lines]
    rows = (
        db.query(models.Move.line_id, func.count(models.Move.id))
        .filter(models.Move.line_id.in_(ids))
        .group_by(models.Move.line_id)
        .all()
    )
    counts = {line_id: count for line_id, count in rows}
    for ln in lines:
        ln.move_count = counts.get(ln.id, 0)


def _attach_completion(db: Session, lines: list[models.Line]) -> None:
    """Mark a line completed if it has at least one COMPLETED training session."""
    for ln in lines:
        ln.completed = False
    if not lines:
        return
    ids = [ln.id for ln in lines]
    completed_ids = {
        row[0]
        for row in db.query(models.TrainingSession.line_id)
        .filter(
            models.TrainingSession.line_id.in_(ids),
            models.TrainingSession.status == "COMPLETED",
        )
        .distinct()
        .all()
    }
    for ln in lines:
        ln.completed = ln.id in completed_ids


def get_line(db: Session, line_id: int) -> models.Line:
    line = db.get(models.Line, line_id)
    if line is None:
        raise HTTPException(status_code=404, detail="Line not found")
    _attach_move_counts(db, [line])
    _attach_completion(db, [line])
    return line


def create_line(db: Session, chapter_id: int, data: schemas.LineCreate) -> models.Line:
    get_chapter(db, chapter_id)
    order_no = data.order_no
    if order_no is None:
        order_no = _next_order(db, models.Line, models.Line.chapter_id, chapter_id)
    line = models.Line(chapter_id=chapter_id, name=data.name, order_no=order_no)
    db.add(line)
    db.commit()
    db.refresh(line)
    line.move_count = 0
    return line


def update_line(db: Session, line_id: int, data: schemas.LineUpdate) -> models.Line:
    line = get_line(db, line_id)
    if data.name is not None:
        line.name = data.name
    if data.order_no is not None:
        line.order_no = data.order_no
    db.commit()
    db.refresh(line)
    _attach_move_counts(db, [line])
    return line


def delete_line(db: Session, line_id: int) -> None:
    line = db.get(models.Line, line_id)
    if line is None:
        raise HTTPException(status_code=404, detail="Line not found")
    db.delete(line)
    db.commit()


def line_moves_out(line: models.Line) -> list[schemas.MoveOut]:
    return [
        schemas.MoveOut(
            id=m.id,
            san=m.san,
            uci=m.uci,
            move_number=m.move_number,
            ply_index=m.ply_index,
            comment=m.comment,
            is_mainline=m.is_mainline,
            side_to_move=m.from_position.side_to_move,
            from_fen=m.from_position.fen,
            to_fen=m.to_position.fen,
        )
        for m in line.moves
    ]


# ----------------------------- helpers -----------------------------
def _next_order(db: Session, model, fk_column, fk_value: int) -> int:
    current_max = (
        db.query(func.coalesce(func.max(model.order_no), 0))
        .filter(fk_column == fk_value)
        .scalar()
    )
    return int(current_max or 0) + 1
