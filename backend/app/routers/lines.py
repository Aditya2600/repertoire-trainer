from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..db import get_db

router = APIRouter(tags=["lines"])


@router.get("/chapters/{chapter_id}/lines", response_model=list[schemas.LineOut])
def list_lines(chapter_id: int, db: Session = Depends(get_db)):
    return crud.chapter_lines(db, chapter_id)


@router.post(
    "/chapters/{chapter_id}/lines",
    response_model=schemas.LineOut,
    status_code=status.HTTP_201_CREATED,
)
def create_line(chapter_id: int, data: schemas.LineCreate, db: Session = Depends(get_db)):
    return crud.create_line(db, chapter_id, data)


@router.get("/lines/{line_id}", response_model=schemas.LineDetailOut)
def get_line(line_id: int, db: Session = Depends(get_db)):
    line = crud.get_line(db, line_id)
    moves = crud.line_moves_out(line)
    return schemas.LineDetailOut(
        id=line.id,
        chapter_id=line.chapter_id,
        name=line.name,
        order_no=line.order_no,
        created_at=line.created_at,
        updated_at=line.updated_at,
        move_count=line.move_count,
        start_fen=(moves[0].from_fen if moves else None),
        moves=moves,
    )


@router.put("/lines/{line_id}", response_model=schemas.LineOut)
def update_line(line_id: int, data: schemas.LineUpdate, db: Session = Depends(get_db)):
    return crud.update_line(db, line_id, data)


@router.delete("/lines/{line_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_line(line_id: int, db: Session = Depends(get_db)):
    crud.delete_line(db, line_id)
