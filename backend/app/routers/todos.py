from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db

router = APIRouter(prefix="/api/todos", tags=["todos"])


@router.get("", response_model=list[schemas.TodoOut])
def list_todos(
    day: date | None = Query(default=None, alias="date"),
    db: Session = Depends(get_db),
):
    return crud.list_todos(db, day=day)


@router.post("", response_model=schemas.TodoOut, status_code=status.HTTP_201_CREATED)
def add_todo(payload: schemas.TodoCreate, db: Session = Depends(get_db)):
    return crud.create_todo(db, payload)


@router.patch("/{todo_id}", response_model=schemas.TodoOut)
def edit_todo(todo_id: int, payload: schemas.TodoUpdate, db: Session = Depends(get_db)):
    return crud.update_todo(db, crud.get_todo(db, todo_id), payload)


@router.delete("/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_todo(todo_id: int, db: Session = Depends(get_db)):
    crud.delete_todo(db, crud.get_todo(db, todo_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
