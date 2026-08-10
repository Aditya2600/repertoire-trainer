from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..db import get_db

router = APIRouter(tags=["chapters"])


@router.get("/courses/{course_id}/chapters", response_model=list[schemas.ChapterOut])
def list_chapters(course_id: int, db: Session = Depends(get_db)):
    return crud.list_chapters(db, course_id)


@router.post(
    "/courses/{course_id}/chapters",
    response_model=schemas.ChapterOut,
    status_code=status.HTTP_201_CREATED,
)
def create_chapter(
    course_id: int, data: schemas.ChapterCreate, db: Session = Depends(get_db)
):
    return crud.create_chapter(db, course_id, data)


@router.get("/chapters/{chapter_id}", response_model=schemas.ChapterDetailOut)
def get_chapter(chapter_id: int, db: Session = Depends(get_db)):
    chapter = crud.get_chapter(db, chapter_id)
    lines = crud.chapter_lines(db, chapter_id)
    return schemas.ChapterDetailOut(
        id=chapter.id,
        course_id=chapter.course_id,
        name=chapter.name,
        order_no=chapter.order_no,
        created_at=chapter.created_at,
        updated_at=chapter.updated_at,
        line_count=chapter.line_count,
        lines=[schemas.LineOut.model_validate(ln) for ln in lines],
    )


@router.put("/chapters/{chapter_id}", response_model=schemas.ChapterOut)
def update_chapter(
    chapter_id: int, data: schemas.ChapterUpdate, db: Session = Depends(get_db)
):
    return crud.update_chapter(db, chapter_id, data)


@router.delete("/chapters/{chapter_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chapter(chapter_id: int, db: Session = Depends(get_db)):
    crud.delete_chapter(db, chapter_id)
