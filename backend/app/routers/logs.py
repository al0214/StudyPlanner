from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/api/logs", tags=["logs"])


@router.get("", response_model=list[schemas.StudyLogOut])
def list_logs(
    day: date | None = Query(default=None, alias="date"),
    start: date | None = None,
    end: date | None = None,
    limit: int = Query(default=300, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    return crud.list_logs(db, day=day, start=start, end=end, limit=limit)


@router.post("", response_model=schemas.StudyLogOut, status_code=status.HTTP_201_CREATED)
def add_log(payload: schemas.StudyLogBase, db: Session = Depends(get_db)):
    return crud.create_log(db, payload)


@router.put("/{log_id}", response_model=schemas.StudyLogOut)
def edit_log(log_id: int, payload: schemas.StudyLogBase, db: Session = Depends(get_db)):
    return crud.update_log(db, crud.get_log(db, log_id), payload)


@router.delete("/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_log(log_id: int, db: Session = Depends(get_db)):
    crud.delete_log(db, crud.get_log(db, log_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
