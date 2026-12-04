from datetime import date

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from .. import schemas
from ..database import get_db
from ..services import roadmap

router = APIRouter(prefix="/api", tags=["roadmap"])


# ---------- 메인 로드맵 ----------

@router.get("/roadmap/tasks", response_model=list[schemas.RoadmapTaskOut])
def list_tasks(tag: str | None = None, db: Session = Depends(get_db)):
    return roadmap.list_tasks(db, tag=tag)


@router.post("/roadmap/tasks", response_model=schemas.RoadmapTaskOut, status_code=status.HTTP_201_CREATED)
def create_task(payload: schemas.RoadmapTaskCreate, db: Session = Depends(get_db)):
    return roadmap.create_task(db, payload)


@router.get("/roadmap/options", response_model=list[schemas.RoadmapOptionTask])
def options(db: Session = Depends(get_db)):
    return roadmap.options(db)


@router.get("/roadmap/calendar")
def calendar_sessions(start: date, end: date, db: Session = Depends(get_db)):
    return roadmap.calendar_sessions(db, start, end)


@router.get("/roadmap/plans", response_model=list[schemas.StudyPlanOut])
def list_study_plans(scheduled_date: date | None = None, db: Session = Depends(get_db)):
    return roadmap.list_study_plans(db, scheduled_date or date.today())


@router.post("/roadmap/plans", response_model=schemas.StudyPlanOut, status_code=status.HTTP_201_CREATED)
def create_study_plan(payload: schemas.StudyPlanCreate, db: Session = Depends(get_db)):
    return roadmap.create_study_plan(db, payload.child_row_id)


@router.post(
    "/roadmap/plans/problem-solving",
    response_model=schemas.StudyPlanOut,
    status_code=status.HTTP_201_CREATED,
)
def create_problem_solving_plan(
    payload: schemas.ProblemSolvingPlanCreate,
    db: Session = Depends(get_db),
):
    return roadmap.create_problem_solving_plan(db, payload)


@router.post("/roadmap/plans/problem-solving/{plan_id}/start", response_model=schemas.StudyPlanOut)
def start_problem_solving_plan(plan_id: int, db: Session = Depends(get_db)):
    return roadmap.start_problem_solving_plan(db, plan_id)


@router.post("/roadmap/plans/problem-solving/{plan_id}/finish", response_model=schemas.StudyPlanOut)
def finish_problem_solving_plan(plan_id: int, db: Session = Depends(get_db)):
    return roadmap.finish_problem_solving_plan(db, plan_id)


@router.put(
    "/roadmap/plans/problem-solving/{plan_id}/times",
    response_model=schemas.StudyPlanOut,
)
def update_problem_solving_plan_times(
    plan_id: int, payload: schemas.PlanTimesUpdate, db: Session = Depends(get_db)
):
    return roadmap.update_problem_solving_plan_times(db, plan_id, payload)


@router.delete(
    "/roadmap/plans/problem-solving/{plan_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_problem_solving_plan(plan_id: int, db: Session = Depends(get_db)):
    roadmap.delete_problem_solving_plan(db, plan_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/roadmap/plans/{plan_id}/start", response_model=schemas.StudyPlanOut)
def start_study_plan(plan_id: int, db: Session = Depends(get_db)):
    return roadmap.start_study_plan(db, plan_id)


@router.post("/roadmap/plans/{plan_id}/finish", response_model=schemas.StudyPlanOut)
def finish_study_plan(plan_id: int, db: Session = Depends(get_db)):
    return roadmap.finish_study_plan(db, plan_id)


@router.put("/roadmap/plans/{plan_id}/times", response_model=schemas.StudyPlanOut)
def update_study_plan_times(
    plan_id: int, payload: schemas.PlanTimesUpdate, db: Session = Depends(get_db)
):
    return roadmap.update_study_plan_times(db, plan_id, payload)


@router.delete("/roadmap/plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_study_plan(plan_id: int, db: Session = Depends(get_db)):
    roadmap.delete_study_plan(db, plan_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/roadmap/tasks/{task_id}", response_model=schemas.RoadmapTaskOut)
def get_task(task_id: int, db: Session = Depends(get_db)):
    return roadmap.get_task(db, task_id)


@router.patch("/roadmap/tasks/{task_id}", response_model=schemas.RoadmapTaskOut)
def update_task(task_id: int, payload: schemas.RoadmapTaskUpdate, db: Session = Depends(get_db)):
    return roadmap.update_task(db, task_id, payload)


@router.delete("/roadmap/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    roadmap.delete_task(db, task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/roadmap/tasks/{task_id}/start", response_model=schemas.RoadmapTaskOut)
def start_task(task_id: int, db: Session = Depends(get_db)):
    return roadmap.start_task(db, task_id)


@router.post("/roadmap/tasks/{task_id}/finish", response_model=schemas.RoadmapTaskOut)
def finish_task(task_id: int, db: Session = Depends(get_db)):
    return roadmap.finish_task(db, task_id)


# ---------- 자식 DB ----------

@router.get("/roadmap/tasks/{task_id}/child-db", response_model=schemas.ChildDbOut)
def get_task_child_db(task_id: int, db: Session = Depends(get_db)):
    return roadmap.get_task_child_db(db, task_id)


@router.post(
    "/roadmap/tasks/{task_id}/child-db",
    response_model=schemas.ChildDbOut,
    status_code=status.HTTP_201_CREATED,
)
def create_task_child_db(task_id: int, payload: schemas.ChildDbCreate, db: Session = Depends(get_db)):
    return roadmap.create_task_child_db(db, task_id, payload)


@router.post(
    "/roadmap/tasks/{task_id}/child-dbs",
    response_model=schemas.ChildDbOut,
    status_code=status.HTTP_201_CREATED,
)
def create_additional_task_child_db(
    task_id: int, payload: schemas.ChildDbCreate, db: Session = Depends(get_db)
):
    return roadmap.create_additional_task_child_db(db, task_id, payload)


@router.get("/child-dbs/{child_db_id}/rows", response_model=list[schemas.ChildRowOut])
def list_child_rows(child_db_id: int, db: Session = Depends(get_db)):
    return roadmap.list_child_rows(db, child_db_id)


@router.post(
    "/child-dbs/{child_db_id}/rows",
    response_model=schemas.ChildRowOut,
    status_code=status.HTTP_201_CREATED,
)
def create_child_row(child_db_id: int, payload: schemas.ChildRowCreate, db: Session = Depends(get_db)):
    return roadmap.create_child_row(db, child_db_id, payload)


@router.patch("/child-dbs/{child_db_id}/rows/{row_id}", response_model=schemas.ChildRowOut)
def update_child_row(
    child_db_id: int, row_id: int, payload: schemas.ChildRowUpdate, db: Session = Depends(get_db)
):
    return roadmap.update_child_row(db, child_db_id, row_id, payload)



@router.delete("/child-dbs/{child_db_id}/rows/{row_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_child_row(child_db_id: int, row_id: int, db: Session = Depends(get_db)):
    roadmap.delete_child_row(db, child_db_id, row_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/child-dbs/{child_db_id}/status", response_model=schemas.ChildDbStatusOut)
def child_db_status(child_db_id: int, db: Session = Depends(get_db)):
    return roadmap.child_db_status(db, child_db_id)


@router.post("/child-dbs/{child_db_id}/recompute", response_model=schemas.ChildDbStatusOut)
def recompute(child_db_id: int, db: Session = Depends(get_db)):
    return roadmap.recompute_parent(db, child_db_id)
