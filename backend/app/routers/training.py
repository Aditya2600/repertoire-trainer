from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import schemas
from ..db import get_db
from ..services import training_service

router = APIRouter(prefix="/training", tags=["training"])


@router.post("/session", response_model=schemas.SessionStateOut)
def create_session(req: schemas.SessionCreateRequest, db: Session = Depends(get_db)):
    session_row, driver = training_service.create_session(db, req)
    return training_service.current(session_row.id)


@router.get("/session/{session_id}/current", response_model=schemas.SessionStateOut)
def current(session_id: int):
    return training_service.current(session_id)


@router.post("/session/{session_id}/move", response_model=schemas.MoveResultOut)
def submit_move(
    session_id: int, body: schemas.MoveSubmitRequest, db: Session = Depends(get_db)
):
    return training_service.submit_move(db, session_id, body.uci, body.time_taken_ms)


@router.post("/session/{session_id}/skip", response_model=schemas.SessionStateOut)
def skip(session_id: int, db: Session = Depends(get_db)):
    return training_service.skip(db, session_id)


@router.post("/session/{session_id}/undo", response_model=schemas.SessionStateOut)
def undo(session_id: int, db: Session = Depends(get_db)):
    return training_service.undo(db, session_id)


@router.get("/session/{session_id}/hint", response_model=schemas.HintOut)
def hint(session_id: int):
    return training_service.hint(session_id)
