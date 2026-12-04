"""메인 로드맵과 자식 DB(강의 목차) 서비스.

핵심 규칙
- 자식 DB의 행이 1개 이상이고, 모든 행의 end_time이 채워지면 메인 일정이 완료된다.
- 메인 일정이 완료되면 같은 태그의 다음 미완료 일정이 시작된다.
- next_task_id가 있으면 그것을 우선하고, 없으면 scheduled_start/id 순으로 고른다.
"""

from datetime import date, datetime, timedelta
import re

from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas
from ..errors import ConflictError, NotFoundError


def subject_from_tag(tag: str | None) -> str | None:
    """'🔢 수학' 같은 태그에서 이모지를 떼고 과목명만 남긴다."""
    text = (tag or "").strip()
    text = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", "", text).strip()
    if not text:
        return None
    return text.split("/")[0].strip()


# ---------- 메인 로드맵 ----------

def list_tasks(db: Session, tag: str | None = None) -> list[models.RoadmapTask]:
    query = db.query(models.RoadmapTask)
    if tag:
        query = query.filter(models.RoadmapTask.tag == tag)
    # 통합 로드맵 CSV의 순서(=id)를 그대로 유지한다.
    tasks = query.order_by(models.RoadmapTask.id).all()
    child_db_ids = [task.child_db_id for task in tasks if task.child_db_id is not None]
    latest_by_child_db: dict[int, datetime] = {}
    if child_db_ids:
        latest_by_child_db = dict(
            db.query(models.ChildRow.child_db_id, func.max(models.ChildRow.end_time))
            .filter(
                models.ChildRow.child_db_id.in_(child_db_ids),
                models.ChildRow.end_time.is_not(None),
            )
            .group_by(models.ChildRow.child_db_id).all()
        )

    for task in tasks:
        # API 응답 전용 파생 필드: 메인 행에서 목차의 마지막 종료 시각을 함께 보여준다.
        task.child_last_end_time = latest_by_child_db.get(task.child_db_id)
    return tasks


def get_task(db: Session, task_id: int) -> models.RoadmapTask:
    task = db.query(models.RoadmapTask).filter(models.RoadmapTask.id == task_id).first()
    if task is None:
        raise NotFoundError("로드맵 일정을 찾을 수 없습니다")
    return task


def create_task(db: Session, payload: schemas.RoadmapTaskCreate) -> models.RoadmapTask:
    data = payload.model_dump()
    status = "done" if data.get("done") else ("in_progress" if data.get("actual_start") else "not_started")
    task = models.RoadmapTask(**data, status=status, raw_json="{}")
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def update_task(db: Session, task_id: int, payload: schemas.RoadmapTaskUpdate) -> models.RoadmapTask:
    task = get_task(db, task_id)
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(task, key, value)
    if data.get("done") is True:
        task.status = "done"
    elif data.get("done") is False and task.status == "done":
        task.status = "in_progress" if task.actual_start else "not_started"
    elif data.get("actual_start") and not task.done:
        task.status = "in_progress"
    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, task_id: int) -> None:
    task = get_task(db, task_id)
    db.query(models.StudyLog).filter(models.StudyLog.roadmap_task_id == task_id).update(
        {models.StudyLog.roadmap_task_id: None}
    )
    child_db = (
        db.query(models.ChildDb).filter(models.ChildDb.id == task.child_db_id).first()
        if task.child_db_id
        else None
    )
    db.delete(task)
    if child_db is not None:
        db.delete(child_db)
    db.commit()


def start_task(db: Session, task_id: int, start: date | None = None) -> models.RoadmapTask:
    task = get_task(db, task_id)
    task.actual_start = start or date.today()
    task.status = "in_progress"
    task.done = False
    db.commit()
    db.refresh(task)
    return task


def finish_task(db: Session, task_id: int, end: date | None = None) -> models.RoadmapTask:
    task = get_task(db, task_id)
    newly_completed = not task.done
    task.actual_end = end or date.today()
    task.done = True
    task.status = "done"
    if newly_completed:
        _start_next_same_tag(db, task)
    db.commit()
    db.refresh(task)
    return task


# ---------- 자식 DB ----------

def get_child_db(db: Session, child_db_id: int) -> models.ChildDb:
    child_db = db.query(models.ChildDb).filter(models.ChildDb.id == child_db_id).first()
    if child_db is None:
        raise NotFoundError("자식 DB를 찾을 수 없습니다")
    return child_db


def get_task_child_db(db: Session, task_id: int) -> models.ChildDb:
    task = get_task(db, task_id)
    if task.child_db_id is None:
        raise NotFoundError("이 일정에 연결된 자식 DB가 없습니다")
    return get_child_db(db, task.child_db_id)


def create_task_child_db(db: Session, task_id: int, payload: schemas.ChildDbCreate) -> models.ChildDb:
    task = get_task(db, task_id)
    if task.child_db_id is not None:
        return get_child_db(db, task.child_db_id)

    name = payload.name or f"{task.title} DB"
    if db.query(models.ChildDb).filter(models.ChildDb.name == name).first():
        raise ConflictError("같은 이름의 자식 DB가 이미 있습니다")

    child_db = models.ChildDb(name=name, parent_task_id=task.id, kind=payload.kind)
    db.add(child_db)
    db.flush()
    task.child_db_id = child_db.id
    db.commit()
    db.refresh(child_db)
    return child_db


def create_additional_task_child_db(
    db: Session, task_id: int, payload: schemas.ChildDbCreate
) -> models.ChildDb:
    """Create another child DB for a task without replacing its primary child DB."""
    task = get_task(db, task_id)
    name = payload.name or f"{task.title} 추가 DB"
    if db.query(models.ChildDb).filter(models.ChildDb.name == name).first():
        raise ConflictError("같은 이름의 자식 DB가 이미 있습니다")

    child_db = models.ChildDb(name=name, parent_task_id=task.id, kind=payload.kind)
    db.add(child_db)
    db.commit()
    db.refresh(child_db)
    return child_db


def list_child_rows(db: Session, child_db_id: int) -> list[models.ChildRow]:
    get_child_db(db, child_db_id)
    return (
        db.query(models.ChildRow)
        .filter(models.ChildRow.child_db_id == child_db_id)
        .order_by(models.ChildRow.seq.is_(None), models.ChildRow.seq, models.ChildRow.id)
        .all()
    )


def get_child_row(db: Session, child_db_id: int, row_id: int) -> models.ChildRow:
    get_child_db(db, child_db_id)
    row = (
        db.query(models.ChildRow)
        .filter(models.ChildRow.id == row_id, models.ChildRow.child_db_id == child_db_id)
        .first()
    )
    if row is None:
        raise NotFoundError("목차 행을 찾을 수 없습니다")
    return row


def create_child_row(db: Session, child_db_id: int, payload: schemas.ChildRowCreate) -> models.ChildRow:
    get_child_db(db, child_db_id)
    row = models.ChildRow(child_db_id=child_db_id, raw_json="{}", **payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    recompute_parent(db, child_db_id)
    return row


def update_child_row(
    db: Session, child_db_id: int, row_id: int, payload: schemas.ChildRowUpdate
) -> models.ChildRow:
    row = get_child_row(db, child_db_id, row_id)
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(row, key, value)
    if row.start_time and row.end_time and row.end_time < row.start_time:
        db.rollback()
        raise ValueError("종료 시간은 시작 시간보다 이후여야 합니다")
    db.commit()
    db.refresh(row)
    recompute_parent(db, child_db_id)
    db.refresh(row)
    return row


def delete_child_row(db: Session, child_db_id: int, row_id: int) -> None:
    row = get_child_row(db, child_db_id, row_id)
    db.delete(row)
    db.commit()
    recompute_parent(db, child_db_id)


def _study_plan_out(plan: models.StudyPlan, row: models.ChildRow, child_db: models.ChildDb, task: models.RoadmapTask):
    return {
        "id": plan.id,
        "kind": "roadmap",
        "scheduled_date": plan.scheduled_date,
        "roadmap_task_id": task.id,
        "roadmap_title": task.title,
        "subject": task.subject or task.tag,
        "child_row_id": row.id,
        "child_db_id": child_db.id,
        "child_db_name": child_db.name,
        "seq": row.seq,
        "child_title": row.title,
        "memo": "",
        "actual_start": plan.actual_start,
        "actual_end": plan.actual_end,
    }


def create_study_plan(db: Session, child_row_id: int) -> dict:
    row = db.query(models.ChildRow).filter(models.ChildRow.id == child_row_id).first()
    if row is None:
        raise NotFoundError("목차 행을 찾을 수 없습니다")
    child_db = get_child_db(db, row.child_db_id)
    if child_db.parent_task_id is None:
        raise ValueError("로드맵 일정과 연결되지 않은 목차는 예정할 수 없습니다")
    task = get_task(db, child_db.parent_task_id)
    if task.done or task.status != "in_progress":
        raise ValueError("진행 중인 로드맵의 목차만 오늘 일정으로 지정할 수 있습니다")
    if row.done or row.end_time is not None:
        raise ValueError("이미 완료된 목차는 다시 예정할 수 없습니다")

    today = date.today()
    plan = (
        db.query(models.StudyPlan)
        .filter(
            models.StudyPlan.child_row_id == row.id,
            models.StudyPlan.scheduled_date == today,
            models.StudyPlan.actual_end.is_(None),
        )
        .first()
    )
    if plan is None:
        plan = models.StudyPlan(
            roadmap_task_id=task.id,
            child_row_id=row.id,
            scheduled_date=today,
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)
    return _study_plan_out(plan, row, child_db, task)


def list_study_plans(db: Session, scheduled_date: date) -> list[dict]:
    records = (
        db.query(models.StudyPlan, models.ChildRow, models.ChildDb, models.RoadmapTask)
        .join(models.ChildRow, models.ChildRow.id == models.StudyPlan.child_row_id)
        .join(models.ChildDb, models.ChildDb.id == models.ChildRow.child_db_id)
        .join(models.RoadmapTask, models.RoadmapTask.id == models.StudyPlan.roadmap_task_id)
        .filter(models.StudyPlan.scheduled_date == scheduled_date)
        .order_by(models.RoadmapTask.id, models.ChildRow.seq, models.StudyPlan.id)
        .all()
    )
    roadmap_plans = [
        _study_plan_out(plan, row, child_db, task)
        for plan, row, child_db, task in records
    ]
    problem_plans = (
        db.query(models.ProblemSolvingPlan)
        .filter(models.ProblemSolvingPlan.scheduled_date == scheduled_date)
        .order_by(models.ProblemSolvingPlan.id)
        .all()
    )
    roadmap_plans.extend(_problem_solving_plan_out(plan) for plan in problem_plans)
    return roadmap_plans


def create_problem_solving_plan(
    db: Session,
    payload: schemas.ProblemSolvingPlanCreate,
) -> dict:
    plan = models.ProblemSolvingPlan(
        scheduled_date=date.today(),
        title=payload.title,
        memo=payload.memo,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return _problem_solving_plan_out(plan)


def _get_problem_solving_plan(db: Session, plan_id: int) -> models.ProblemSolvingPlan:
    plan = db.query(models.ProblemSolvingPlan).filter(
        models.ProblemSolvingPlan.id == plan_id
    ).first()
    if plan is None:
        raise NotFoundError("문제 풀이 계획을 찾을 수 없습니다")
    return plan


def start_problem_solving_plan(db: Session, plan_id: int) -> dict:
    plan = _get_problem_solving_plan(db, plan_id)
    if plan.scheduled_date != date.today():
        raise ValueError("오늘 예정된 항목만 시작할 수 있습니다")
    if plan.actual_end is not None:
        raise ValueError("이미 종료된 항목입니다")
    if plan.actual_start is None:
        plan.actual_start = datetime.now().replace(microsecond=0)
        db.commit()
        db.refresh(plan)
    return _problem_solving_plan_out(plan)


def _problem_solving_plan_out(plan: models.ProblemSolvingPlan) -> dict:
    return {
        "id": plan.id,
        "kind": "problem_solving",
        "scheduled_date": plan.scheduled_date,
        "roadmap_task_id": None,
        "roadmap_title": None,
        "subject": "문제 풀이",
        "child_row_id": None,
        "child_db_id": None,
        "child_db_name": None,
        "seq": None,
        "child_title": plan.title,
        "memo": plan.memo,
        "actual_start": plan.actual_start,
        "actual_end": plan.actual_end,
    }


def _problem_solving_log(db: Session, plan: models.ProblemSolvingPlan):
    log = (
        db.query(models.StudyLog)
        .filter(models.StudyLog.problem_solving_plan_id == plan.id)
        .first()
    )
    if log is not None or plan.actual_start is None or plan.actual_end is None:
        return log

    memo = "\n".join(part for part in (plan.title, plan.memo) if part)
    return _legacy_plan_log(
        db, plan,
        models.StudyLog.subject == "문제 풀이",
        models.StudyLog.memo == memo,
    )


def _legacy_plan_log(db: Session, plan, *criteria):
    """연결 키가 없던 시절의 완료 기록은 기존 시간까지 일치할 때만 사용한다."""
    start, end = plan.actual_start, plan.actual_end
    same_day = start.date() == end.date()
    matches = db.query(models.StudyLog).filter(
        *criteria,
        models.StudyLog.study_plan_id.is_(None),
        models.StudyLog.problem_solving_plan_id.is_(None),
        models.StudyLog.date == start.date(),
        models.StudyLog.start_time == (start.time() if same_day else None),
        models.StudyLog.end_time == (end.time() if same_day else None),
        models.StudyLog.minutes == max(1, (int((end - start).total_seconds()) + 30) // 60),
    ).limit(2).all()
    if len(matches) > 1:
        raise ConflictError("같은 시간의 기존 공부 기록이 여러 개여서 수정할 기록을 구분할 수 없습니다")
    return matches[0] if matches else None


def update_problem_solving_plan_times(
    db: Session, plan_id: int, payload: schemas.PlanTimesUpdate
) -> dict:
    plan = _get_problem_solving_plan(db, plan_id)
    log = _problem_solving_log(db, plan)
    plan.actual_start = payload.actual_start
    plan.actual_end = payload.actual_end

    if payload.actual_start is not None and payload.actual_end is not None:
        elapsed_seconds = int((payload.actual_end - payload.actual_start).total_seconds())
        same_day = payload.actual_start.date() == payload.actual_end.date()
        memo = "\n".join(part for part in (plan.title, plan.memo) if part)
        if log is None:
            log = models.StudyLog(
                subject="문제 풀이",
                memo=memo,
                problem_solving_plan_id=plan.id,
            )
            db.add(log)
        log.date = payload.actual_start.date()
        log.subject = "문제 풀이"
        log.minutes = max(1, (elapsed_seconds + 30) // 60)
        log.memo = memo
        log.start_time = payload.actual_start.time() if same_day else None
        log.end_time = payload.actual_end.time() if same_day else None
        log.problem_solving_plan_id = plan.id
    elif log is not None:
        db.delete(log)

    db.commit()
    db.refresh(plan)
    return _problem_solving_plan_out(plan)


def finish_problem_solving_plan(db: Session, plan_id: int) -> dict:
    plan = _get_problem_solving_plan(db, plan_id)
    if plan.scheduled_date != date.today():
        raise ValueError("오늘 예정된 항목만 종료할 수 있습니다")
    if plan.actual_start is None:
        raise ValueError("먼저 시작 버튼을 눌러 주세요")
    if plan.actual_end is not None:
        raise ValueError("이미 종료된 항목입니다")

    ended = datetime.now().replace(microsecond=0)
    elapsed_seconds = int((ended - plan.actual_start).total_seconds())
    if elapsed_seconds <= 0:
        raise ValueError("시작 후 시간이 지나야 종료할 수 있습니다")
    plan.actual_end = ended
    minutes = max(1, (elapsed_seconds + 30) // 60)
    db.add(
        models.StudyLog(
            date=plan.actual_start.date(),
            subject="문제 풀이",
            minutes=minutes,
            memo="\n".join(part for part in (plan.title, plan.memo) if part),
            start_time=plan.actual_start.time() if plan.actual_start.date() == ended.date() else None,
            end_time=ended.time() if plan.actual_start.date() == ended.date() else None,
            problem_solving_plan_id=plan.id,
        )
    )
    db.commit()
    db.refresh(plan)
    return _problem_solving_plan_out(plan)


def delete_problem_solving_plan(db: Session, plan_id: int) -> None:
    plan = _get_problem_solving_plan(db, plan_id)
    if plan.actual_start is not None:
        raise ValueError("시작된 항목은 예정 취소할 수 없습니다")
    db.delete(plan)
    db.commit()


def _get_study_plan(db: Session, plan_id: int):
    record = (
        db.query(models.StudyPlan, models.ChildRow, models.ChildDb, models.RoadmapTask)
        .join(models.ChildRow, models.ChildRow.id == models.StudyPlan.child_row_id)
        .join(models.ChildDb, models.ChildDb.id == models.ChildRow.child_db_id)
        .join(models.RoadmapTask, models.RoadmapTask.id == models.StudyPlan.roadmap_task_id)
        .filter(models.StudyPlan.id == plan_id)
        .first()
    )
    if record is None:
        raise NotFoundError("오늘 공부 예정 항목을 찾을 수 없습니다")
    return record


def start_study_plan(db: Session, plan_id: int) -> dict:
    plan, row, child_db, task = _get_study_plan(db, plan_id)
    if plan.scheduled_date != date.today():
        raise ValueError("오늘 예정된 항목만 시작할 수 있습니다")
    if plan.actual_end is not None:
        raise ValueError("이미 종료된 항목입니다")
    if plan.actual_start is None:
        now = datetime.now().replace(microsecond=0)
        plan.actual_start = now
        row.start_time = now
        row.done = False
        db.commit()
        db.refresh(plan)
    return _study_plan_out(plan, row, child_db, task)


def finish_study_plan(db: Session, plan_id: int) -> dict:
    plan, row, child_db, task = _get_study_plan(db, plan_id)
    if plan.scheduled_date != date.today():
        raise ValueError("오늘 예정된 항목만 종료할 수 있습니다")
    if plan.actual_start is None:
        raise ValueError("먼저 시작 버튼을 눌러 주세요")
    if plan.actual_end is not None:
        raise ValueError("이미 종료된 항목입니다")

    ended = datetime.now().replace(microsecond=0)
    elapsed_seconds = int((ended - plan.actual_start).total_seconds())
    if elapsed_seconds <= 0:
        raise ValueError("시작 후 시간이 지나야 종료할 수 있습니다")
    plan.actual_end = ended
    row.end_time = ended
    row.done = True

    minutes = max(1, (elapsed_seconds + 30) // 60)
    same_day = plan.actual_start.date() == ended.date()
    db.add(
        models.StudyLog(
            date=plan.actual_start.date(),
            subject=task.subject or task.tag or "공부",
            minutes=minutes,
            memo=f"로드맵: {row.title}",
            start_time=plan.actual_start.time() if same_day else None,
            end_time=ended.time() if same_day else None,
            roadmap_task_id=task.id,
            child_row_id=row.id,
            study_plan_id=plan.id,
        )
    )
    db.commit()
    db.refresh(plan)
    recompute_parent(db, child_db.id)
    return _study_plan_out(plan, row, child_db, task)


def _study_plan_log(
    db: Session,
    plan: models.StudyPlan,
    row: models.ChildRow,
    task: models.RoadmapTask,
):
    log = db.query(models.StudyLog).filter(models.StudyLog.study_plan_id == plan.id).first()
    if log is not None or plan.actual_start is None or plan.actual_end is None:
        return log
    return _legacy_plan_log(
        db, plan,
        models.StudyLog.roadmap_task_id == task.id,
        models.StudyLog.child_row_id == row.id,
        models.StudyLog.memo == f"로드맵: {row.title}",
    )


def update_study_plan_times(
    db: Session, plan_id: int, payload: schemas.PlanTimesUpdate
) -> dict:
    plan, row, child_db, task = _get_study_plan(db, plan_id)
    log = _study_plan_log(db, plan, row, task)
    plan.actual_start = payload.actual_start
    plan.actual_end = payload.actual_end
    row.start_time = payload.actual_start
    row.end_time = payload.actual_end
    row.done = payload.actual_end is not None

    if payload.actual_start is not None and payload.actual_end is not None:
        elapsed_seconds = int((payload.actual_end - payload.actual_start).total_seconds())
        same_day = payload.actual_start.date() == payload.actual_end.date()
        if log is None:
            log = models.StudyLog(
                subject=task.subject or task.tag or "공부",
                memo=f"로드맵: {row.title}",
                roadmap_task_id=task.id,
                child_row_id=row.id,
                study_plan_id=plan.id,
            )
            db.add(log)
        log.date = payload.actual_start.date()
        log.subject = task.subject or task.tag or "공부"
        log.minutes = max(1, (elapsed_seconds + 30) // 60)
        log.memo = f"로드맵: {row.title}"
        log.start_time = payload.actual_start.time() if same_day else None
        log.end_time = payload.actual_end.time() if same_day else None
        log.roadmap_task_id = task.id
        log.child_row_id = row.id
        log.study_plan_id = plan.id
    elif log is not None:
        db.delete(log)

    db.commit()
    db.refresh(plan)
    recompute_parent(db, child_db.id, start_next=False)
    return _study_plan_out(plan, row, child_db, task)


def delete_study_plan(db: Session, plan_id: int) -> None:
    plan, _, _, _ = _get_study_plan(db, plan_id)
    if plan.actual_start is not None:
        raise ValueError("시작된 항목은 예정 취소할 수 없습니다")
    db.delete(plan)
    db.commit()


# ---------- 완료 판정 + 다음 일정 시작 ----------

def child_db_status(db: Session, child_db_id: int) -> dict:
    child_db = get_child_db(db, child_db_id)
    rows = db.query(models.ChildRow).filter(models.ChildRow.child_db_id == child_db_id).all()
    total = len(rows)
    filled = sum(1 for row in rows if row.end_time is not None)
    last_end = max((row.end_time for row in rows if row.end_time is not None), default=None)
    parent = get_task(db, child_db.parent_task_id) if child_db.parent_task_id else None
    return {
        "child_db_id": child_db.id,
        "parent_task_id": child_db.parent_task_id,
        "total": total,
        "filled_end": filled,
        "last_end_time": last_end,
        "all_end_filled": total > 0 and filled == total,
        "parent_done": bool(parent.done) if parent else False,
        "started_next_task_id": None,
    }


def recompute_parent(db: Session, child_db_id: int, *, start_next: bool = True) -> dict:
    """자식 DB 상태를 다시 계산해 메인 일정 완료/다음 시작을 동기화한다.

    start_next=False는 가져오기처럼 현재 상태만 반영하고 싶을 때 사용한다.
    """
    child_db = get_child_db(db, child_db_id)
    status = child_db_status(db, child_db_id)
    if child_db.parent_task_id is None:
        return status

    parent = get_task(db, child_db.parent_task_id)
    first_start = (
        db.query(models.ChildRow.start_time)
        .filter(
            models.ChildRow.child_db_id == child_db_id,
            models.ChildRow.start_time.is_not(None),
        )
        .order_by(models.ChildRow.start_time)
        .first()
    )
    if first_start is not None:
        parent.actual_start = first_start[0].date()
        if not parent.done:
            parent.status = "in_progress"

    if not status["all_end_filled"]:
        # 자식이 비었거나 아직 끝나지 않았으면 아무것도 바꾸지 않는다.
        status["parent_done"] = bool(parent.done)
        db.commit()
        return status

    end_date = status["last_end_time"].date()
    newly_completed = not parent.done
    if parent.actual_end != end_date or newly_completed:
        parent.actual_end = end_date
        parent.done = True
        parent.status = "done"

    next_id = _start_next_same_tag(db, parent) if start_next and newly_completed else None
    db.commit()
    status["parent_done"] = True
    status["started_next_task_id"] = next_id
    return status


def _pick_next_task(db: Session, parent: models.RoadmapTask) -> models.RoadmapTask | None:
    if parent.next_task_id:
        candidate = (
            db.query(models.RoadmapTask)
            .filter(models.RoadmapTask.id == parent.next_task_id)
            .first()
        )
        if candidate is not None and not candidate.done and candidate.id != parent.id:
            return candidate

    if not parent.tag:
        return None

    return (
        db.query(models.RoadmapTask)
        .filter(
            models.RoadmapTask.tag == parent.tag,
            models.RoadmapTask.id != parent.id,
            models.RoadmapTask.done.is_(False),
        )
        .order_by(
            # 아직 시작하지 않은 일정을 먼저 고른다.
            models.RoadmapTask.actual_start.is_not(None),
            models.RoadmapTask.scheduled_start.is_(None),
            models.RoadmapTask.scheduled_start,
            models.RoadmapTask.id,
        )
        .first()
    )


def _start_next_same_tag(db: Session, parent: models.RoadmapTask) -> int | None:
    candidate = _pick_next_task(db, parent)
    if candidate is None:
        return None
    if candidate.actual_start is None:
        start = parent.actual_end or date.today()
        candidate.actual_start = start
        candidate.status = "in_progress"
    elif candidate.status == "not_started":
        candidate.status = "in_progress"
    return candidate.id


# ---------- 공부 기록 위치 선택용 ----------

def options(db: Session) -> list[dict]:
    tasks = list_tasks(db)
    child_ids = [task.child_db_id for task in tasks if task.child_db_id is not None]
    rows_by_db = {}
    if child_ids:
        rows = db.query(models.ChildRow).filter(models.ChildRow.child_db_id.in_(child_ids)).order_by(
            models.ChildRow.seq.is_(None), models.ChildRow.seq, models.ChildRow.id
        )
        for row in rows:
            rows_by_db.setdefault(row.child_db_id, []).append(row)
    result = []
    for task in tasks:
        result.append(
            {
                "id": task.id,
                "tag": task.tag,
                "title": task.title,
                "done": task.done,
                "status": task.status,
                "child_db_id": task.child_db_id,
                "child_rows": [
                    {
                        "id": row.id,
                        "child_db_id": row.child_db_id,
                        "seq": row.seq,
                        "title": row.title,
                        "start_time": row.start_time,
                        "end_time": row.end_time,
                        "done": row.done,
                    }
                    for row in rows_by_db.get(task.child_db_id, ())
                ],
            }
        )
    return result


def calendar_sessions(db: Session, start: date, end: date) -> list[dict]:
    """자식 DB에 가져온 실제 공부 구간을 캘린더용 일별 블록으로 반환한다."""
    completed_plan = db.query(models.StudyPlan.id).filter(
        models.StudyPlan.child_row_id == models.ChildRow.id,
        models.StudyPlan.actual_end.is_not(None),
    ).exists()
    rows = (
        db.query(models.ChildRow, models.RoadmapTask)
        .join(models.ChildDb, models.ChildDb.id == models.ChildRow.child_db_id)
        .join(models.RoadmapTask, models.RoadmapTask.id == models.ChildDb.parent_task_id)
        .filter(
            models.ChildRow.start_time.is_not(None),
            models.ChildRow.end_time.is_not(None),
            models.ChildRow.start_time < datetime.combine(end, datetime.max.time()),
            models.ChildRow.end_time > datetime.combine(start, datetime.min.time()),
            ~completed_plan,
        )
        .all()
    )

    result = []
    range_start = datetime.combine(start, datetime.min.time())
    range_end = datetime.combine(end + timedelta(days=1), datetime.min.time())
    for row, task in rows:
        cursor = max(row.start_time, range_start)
        clipped_end = min(row.end_time, range_end)
        while cursor.date() <= end and cursor < clipped_end:
            next_day = datetime.combine(cursor.date() + timedelta(days=1), datetime.min.time())
            segment_end = min(clipped_end, next_day)
            if segment_end > cursor:
                subject = task.subject or task.tag or "로드맵"
                result.append(
                    {
                        "id": f"roadmap-{row.id}-{cursor.date().isoformat()}",
                        "date": cursor.date(),
                        "subject": subject,
                        "title": row.title,
                        "start_time": cursor.strftime("%H:%M:%S"),
                        "end_time": segment_end.strftime("%H:%M:%S"),
                        "minutes": int((segment_end - cursor).total_seconds() // 60),
                        "source": "roadmap",
                    }
                )
            cursor = next_day
    return sorted(result, key=lambda item: (item["date"], item["start_time"], item["id"]))


def datetime_or_none(value: datetime | None) -> datetime | None:
    return value
