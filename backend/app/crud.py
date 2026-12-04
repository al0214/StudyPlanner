from datetime import date

from sqlalchemy.orm import Session

from . import models, schemas
from .errors import NotFoundError


def list_logs(
    db: Session,
    day: date | None = None,
    start: date | None = None,
    end: date | None = None,
    limit: int = 300,
) -> list[models.StudyLog]:
    query = db.query(models.StudyLog)
    if day is not None:
        query = query.filter(models.StudyLog.date == day)
    if start is not None:
        query = query.filter(models.StudyLog.date >= start)
    if end is not None:
        query = query.filter(models.StudyLog.date <= end)
    return query.order_by(models.StudyLog.date.desc(), models.StudyLog.id.desc()).limit(limit).all()


def get_log(db: Session, log_id: int) -> models.StudyLog:
    log = db.query(models.StudyLog).filter(models.StudyLog.id == log_id).first()
    if log is None:
        raise NotFoundError("기록을 찾을 수 없습니다")
    return log


def create_log(db: Session, payload: schemas.StudyLogBase) -> models.StudyLog:
    log = models.StudyLog(**payload.model_dump())
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def update_log(db: Session, log: models.StudyLog, payload: schemas.StudyLogBase) -> models.StudyLog:
    for key, value in payload.model_dump().items():
        setattr(log, key, value)
    db.commit()
    db.refresh(log)
    return log


def delete_log(db: Session, log: models.StudyLog) -> None:
    db.delete(log)
    db.commit()


def list_todos(db: Session, day: date | None = None) -> list[models.Todo]:
    query = db.query(models.Todo)
    if day is not None:
        query = query.filter(models.Todo.date == day)
    return query.order_by(models.Todo.done, models.Todo.id).all()


def get_todo(db: Session, todo_id: int) -> models.Todo:
    todo = db.query(models.Todo).filter(models.Todo.id == todo_id).first()
    if todo is None:
        raise NotFoundError("할 일을 찾을 수 없습니다")
    return todo


def create_todo(db: Session, payload: schemas.TodoCreate) -> models.Todo:
    todo = models.Todo(**payload.model_dump())
    db.add(todo)
    db.commit()
    db.refresh(todo)
    return todo


def update_todo(db: Session, todo: models.Todo, payload: schemas.TodoUpdate) -> models.Todo:
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(todo, key, value)
    db.commit()
    db.refresh(todo)
    return todo


def delete_todo(db: Session, todo: models.Todo) -> None:
    db.delete(todo)
    db.commit()
