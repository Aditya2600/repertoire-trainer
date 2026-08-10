from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import schemas
from ..db import get_db
from ..services import seed_service

router = APIRouter(tags=["seed"])


@router.post("/seed", response_model=schemas.SeedResponse)
def seed(db: Session = Depends(get_db)):
    return seed_service.seed(db)
