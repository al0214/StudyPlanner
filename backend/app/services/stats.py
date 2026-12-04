from collections import defaultdict
from calendar import monthrange
from datetime import date, datetime, time, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import models, schemas


def build_stats(
    db: Session,
    today: date,
    period: str = "total",
) -> schemas.StatsOut:
    by_date: dict[date, int] = defaultdict(int)
    by_subject: dict[str, int] = defaultdict(int)

    logs = db.query(models.StudyLog.date, models.StudyLog.subject, func.sum(models.StudyLog.minutes))
    for day, subject, minutes in logs.group_by(models.StudyLog.date, models.StudyLog.subject):
        by_date[day] += minutes
        by_subject[subject.strip()] += minutes

    # 가져온 로드맵 목차의 실제 공부 구간도 통계에 포함한다.
    # 이미 StudyLog로 연결된 목차는 이중 합산하지 않는다.
    linked_row_ids = db.query(models.StudyLog.child_row_id).filter(models.StudyLog.child_row_id.is_not(None))
    sessions = (
        db.query(models.ChildRow.start_time, models.ChildRow.end_time,
                 models.RoadmapTask.subject, models.RoadmapTask.tag, models.ChildDb.name)
        .select_from(models.ChildRow)
        .join(models.ChildDb, models.ChildDb.id == models.ChildRow.child_db_id)
        .join(models.RoadmapTask, models.RoadmapTask.id == models.ChildDb.parent_task_id)
        .filter(
            models.ChildRow.end_time > models.ChildRow.start_time,
            ~models.ChildRow.id.in_(linked_row_ids),
        )
        .all()
    )
    for start, end, task_subject, tag, name in sessions:
        subject = (task_subject or tag or name).strip()
        cursor = start
        while cursor < end:
            midnight = datetime.combine(cursor.date() + timedelta(days=1), time.min)
            segment_end = min(end, midnight)
            minutes = int((segment_end - cursor).total_seconds() // 60)
            if minutes > 0:
                by_date[cursor.date()] += minutes
                by_subject[subject] += minutes
            cursor = segment_end

    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    week_minutes = sum(
        minutes for day, minutes in by_date.items() if week_start <= day <= week_end
    )

    # 오늘 기록이 없으면 어제까지의 연속 기록을 유지한다.
    cursor = today if by_date.get(today, 0) > 0 else today - timedelta(days=1)
    streak = 0
    while by_date.get(cursor, 0) > 0:
        streak += 1
        cursor -= timedelta(days=1)

    last_7_days = [
        schemas.DayStat(date=today - timedelta(days=i), minutes=by_date.get(today - timedelta(days=i), 0))
        for i in range(6, -1, -1)
    ]
    top_subjects = sorted(by_subject.items(), key=lambda item: -item[1])[:8]
    if period == "week":
        period_start = week_start
        period_end = week_end
    elif period == "month":
        period_start = today.replace(day=1)
        period_end = today.replace(day=monthrange(today.year, today.month)[1])
    elif period == "year":
        period_start = today.replace(month=1, day=1)
        period_end = today.replace(month=12, day=31)
    elif period == "total":
        period_start = None
        period_end = None
    else:
        raise ValueError("누적 기간은 week, month, year, total 중 하나여야 합니다")

    selected_period_minutes = sum(
        minutes
        for day, minutes in by_date.items()
        if period_start is None or period_start <= day <= period_end
    )

    return schemas.StatsOut(
        today_minutes=by_date.get(today, 0),
        week_minutes=week_minutes,
        total_minutes=sum(by_date.values()),
        streak=streak,
        by_subject=[schemas.SubjectStat(subject=name, minutes=minutes) for name, minutes in top_subjects],
        last_7_days=last_7_days,
        selected_period=period,
        selected_period_minutes=selected_period_minutes,
    )
