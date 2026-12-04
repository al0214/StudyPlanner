"""mi/HOME/DATABASE의 로드맵 DB를 앱으로 가져온다.

대상
- 통합 로드맵 (메인 로드맵 28행, 스크린샷과 같은 순서)
- 수학: 개념의 신 대수 + 문제 풀이(하나로 합침), 중학도형수학
- 머신러닝: 핸즈온 머신러닝, 혼공머_ 로드맵, 혼자 공부하는 머신러닝 50%
- 프로젝트: FastAPI 로드맵, 환경 지식 로드맵
- 데이터 분석: 데이터분석 로드맵

원칙
- 메인 로드맵 28행은 통합 로드맵 CSV의 순서를 그대로 유지한다.
- 자식 DB는 각 메인 일정에 연결하고, 원본의 실제 시작·종료 시각을 그대로 가져온다.
- 기존 목차와 연결된 계획·기록을 보존하고 새 목차만 추가한다.
- 이전 실행에서 자동 생성된 별도 메인 일정(database-folder:*)은 정리한다.
- 사용 예:
    poetry run python -m backend.scripts.import_database_folder
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from backend.app import models
from backend.app.config import BACKEND_DIR
from backend.app.database import SessionLocal, init_db
from backend.app.services import roadmap as roadmap_service
from backend.app.services.roadmap import subject_from_tag
from backend.scripts.backup_db import backup
from backend.scripts.migrate_study_planner import (
    nfc,
    parse_bool,
    parse_date,
    parse_schedule,
    read_csv,
)

ROOT = BACKEND_DIR.parent
DATABASE_DIR = ROOT / "mi" / "HOME" / "DATABASE"
MAIN_SOURCE = "mi/HOME/DATABASE/통합 로드맵 e820018dd16746f7972cfebbc44c3162.csv"
AUTO_SOURCE_PREFIX = "database-folder:"

# (폴더, 파일 접두어, 행 제목 앞에 붙일 이름)
Source = tuple[str, str, str | None]

# order_key: 통합 로드맵 CSV의 1-based 행 번호. 메인 일정 순서를 고정한다.
CHILD_SPECS: list[dict] = [
    {
        "name": "개념의 신 대수",
        "tag": "🔢 수학",
        "parent_row": 8,
        "sources": [("수학/main DB", "개념의 신 대수", None)],
        "legacy_names": ["개념의 신 대수", "대수 강의 (개념의 신 + 문제 풀이)"],
    },
    {
        "name": "문제 풀이",
        "tag": "🔢 수학",
        "parent_row": 1,
        "sources": [("수학/main DB", "문제 풀이", None)],
        "legacy_names": ["문제 풀이"],
    },
    {
        "name": "중학도형수학",
        "tag": "🔢 수학",
        "parent_row": 7,
        "sources": [("수학/main DB", "중학도형수학", None)],
        "legacy_names": ["중학도형수학"],
    },
    {
        "name": "핸즈온 머신러닝",
        "tag": "💻 ML/코딩",
        "parent_row": 9,
        "sources": [("머신러닝 로드맵/main DB", "핸즈온 머신러닝", None)],
        "legacy_names": ["핸즈온 머신러닝"],
    },
    {
        "name": "혼공머_ 로드맵",
        "tag": "💻 ML/코딩",
        "parent_row": 5,
        "sources": [("머신러닝 로드맵/main DB", "혼공머_ 로드맵", None)],
        "legacy_names": ["혼공머_ 로드맵"],
    },
    {
        "name": "혼자 공부하는 머신러닝 50%",
        "tag": "💻 ML/코딩",
        "parent_row": 2,
        "sources": [("통합 로드맵/[혼자 공부하는 머신러닝] 50%", "제목 없음", None)],
        "legacy_names": ["혼자 공부하는 머신러닝 50%"],
    },
    {
        "name": "FastAPI 로드맵",
        "tag": "🖥️ 인프라",
        "parent_row": 6,
        "sources": [("프로젝트 로드맵", "FastAPI 로드맵", None)],
        "legacy_names": ["FastAPI 로드맵"],
    },
    {
        "name": "환경 지식 로드맵",
        "tag": "🖥️ 인프라",
        "parent_row": 3,
        "sources": [("프로젝트 로드맵", "환경 지식 로드맵", None)],
        "legacy_names": ["환경 지식 로드맵"],
    },
    {
        "name": "데이터분석 로드맵",
        "tag": "🚀 프로젝트",
        "parent_row": 15,
        "sources": [("데이터 분석", "데이터분석 로드맵", None)],
        "legacy_names": ["데이터분석 로드맵"],
    },
]

DATETIME_PATTERN = re.compile(
    r"(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일"
    r"(?:\s*(오전|오후)?\s*(\d{1,2})\s*:\s*(\d{2}))?"
)
ISO_DATETIME_PATTERN = re.compile(
    r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{2}))?"
)


def parse_datetime_value(value: str | None) -> datetime | None:
    """'2026년 11월 30일 13:37 (GMT+9)' 같은 값을 datetime으로 바꾼다.

    날짜만 있으면 00:00으로 저장하고, 오전/오후가 붙은 값도 처리한다.
    """
    text = nfc(value)
    if not text:
        return None

    match = DATETIME_PATTERN.search(text)
    if match:
        year, month, day, meridiem, hour, minute = match.groups()
        hour_value = int(hour) if hour else 0
        minute_value = int(minute) if minute else 0
        if meridiem == "오후" and hour_value < 12:
            hour_value += 12
        elif meridiem == "오전" and hour_value == 12:
            hour_value = 0
        try:
            return datetime(int(year), int(month), int(day), hour_value, minute_value)
        except ValueError:
            return None

    match = ISO_DATETIME_PATTERN.search(text)
    if match:
        year, month, day, hour, minute = match.groups()
        try:
            return datetime(
                int(year),
                int(month),
                int(day),
                int(hour) if hour else 0,
                int(minute) if minute else 0,
            )
        except ValueError:
            return None
    return None


def find_csv(folder: str, prefix: str) -> Path:
    directory = DATABASE_DIR / folder
    for path in sorted(directory.iterdir()):
        if path.suffix.lower() != ".csv" or path.name.endswith("_all.csv"):
            continue
        if nfc(path.name).startswith(prefix):
            return path
    raise FileNotFoundError(f"CSV를 찾지 못했습니다: {folder}/{prefix}")


def clear_child_rows(db, child_db: models.ChildDb) -> None:
    row_ids = [
        row_id
        for (row_id,) in db.query(models.ChildRow.id)
        .filter(models.ChildRow.child_db_id == child_db.id)
        .all()
    ]
    if row_ids:
        db.query(models.StudyLog).filter(models.StudyLog.child_row_id.in_(row_ids)).update(
            {models.StudyLog.child_row_id: None}, synchronize_session=False
        )
    db.query(models.ChildRow).filter(models.ChildRow.child_db_id == child_db.id).delete(
        synchronize_session=False
    )
    db.flush()


def delete_child_db(db, child_db: models.ChildDb) -> None:
    clear_child_rows(db, child_db)
    db.delete(child_db)


def cleanup_orphan_rows(db) -> int:
    """자식 DB가 삭제된 뒤 남은 고아 행을 정리한다."""
    orphan_ids = [
        row_id
        for (row_id,) in db.query(models.ChildRow.id)
        .filter(~models.ChildRow.child_db_id.in_(db.query(models.ChildDb.id)))
        .all()
    ]
    if not orphan_ids:
        return 0
    db.query(models.StudyLog).filter(models.StudyLog.child_row_id.in_(orphan_ids)).update(
        {models.StudyLog.child_row_id: None}, synchronize_session=False
    )
    db.query(models.ChildRow).filter(models.ChildRow.id.in_(orphan_ids)).delete(
        synchronize_session=False
    )
    db.commit()
    return len(orphan_ids)


def cleanup_auto_parents(db) -> int:
    """이전 실행에서 자식 DB를 붙이려고 만든 별도 메인 일정을 정리한다."""
    tasks = (
        db.query(models.RoadmapTask)
        .filter(models.RoadmapTask.source_path.like(f"{AUTO_SOURCE_PREFIX}%"))
        .all()
    )
    for task in tasks:
        db.query(models.StudyLog).filter(models.StudyLog.roadmap_task_id == task.id).update(
            {models.StudyLog.roadmap_task_id: None}, synchronize_session=False
        )
        if task.child_db_id:
            child_db = (
                db.query(models.ChildDb)
                .filter(models.ChildDb.id == task.child_db_id)
                .first()
            )
            if child_db is not None:
                delete_child_db(db, child_db)
        db.delete(task)
    db.commit()
    return len(tasks)


def import_main_roadmap(db) -> dict:
    path = ROOT / MAIN_SOURCE
    rows = read_csv(path)
    created = updated = 0

    for index, row in enumerate(rows, start=1):
        title = nfc(row.get("주차별 세부 목표 및 교재 목차 (TOC)"))
        if not title:
            continue

        tag = nfc(row.get("태그")) or None
        scheduled_start, scheduled_end = parse_schedule(row.get("예정 일정"))
        actual_start = parse_date(row.get("실제 시작일 (비워둠)"))
        actual_end = parse_date(row.get("실제 종료일 (비워둠)"))
        done = parse_bool(row.get("완료 상태"))
        status = "done" if done else ("in_progress" if actual_start else "not_started")

        task = (
            db.query(models.RoadmapTask)
            .filter(
                models.RoadmapTask.source_path == MAIN_SOURCE,
                models.RoadmapTask.source_row == index,
            )
            .first()
        )
        if task is None:
            task = models.RoadmapTask(
                source_path=MAIN_SOURCE, source_row=index, raw_json="{}"
            )
            db.add(task)
            created += 1
        else:
            updated += 1

        task.tag = tag
        task.subject = subject_from_tag(tag)
        task.title = title
        task.scheduled_start = scheduled_start
        task.scheduled_end = scheduled_end
        task.actual_start = actual_start
        task.actual_end = actual_end
        task.done = done
        task.status = status
        task.predicted_end = parse_date(row.get("예상 종료 일정"))
        task.raw_json = json.dumps(row, ensure_ascii=False)

    db.commit()
    return {"rows": len(rows), "created": created, "updated": updated}


def row_title(row: dict) -> str:
    primary = nfc(row.get("주차별 세부 목표 및 교재 목차 (TOC)"))
    if primary:
        return primary

    chapter = nfc(row.get("목차"))
    detail = nfc(row.get("세부 목차"))
    if chapter and detail and chapter != detail:
        return f"{chapter} · {detail}"
    return chapter or detail or nfc(row.get("이름"))


def row_done(row: dict, end_time: datetime | None) -> bool:
    for key in ("수강 완료", "완료 현황", "완료 상태", "수강 여부"):
        if key in row:
            return parse_bool(row.get(key))
    # 완료 컬럼이 없는 DB는 종료 시각이 있으면 완료로 본다.
    return end_time is not None


def ensure_child_db(db, parent: models.RoadmapTask, spec: dict) -> models.ChildDb:
    name = spec["name"]
    for legacy in spec.get("legacy_names", []):
        if legacy == name:
            continue
        old = db.query(models.ChildDb).filter(models.ChildDb.name == legacy).first()
        if old is not None:
            delete_child_db(db, old)

    child_db = db.query(models.ChildDb).filter(models.ChildDb.name == name).first()
    if child_db is None:
        child_db = models.ChildDb(name=name, parent_task_id=parent.id, kind="lectures")
        db.add(child_db)
        db.flush()
    else:
        child_db.parent_task_id = parent.id

    parent.child_db_id = child_db.id
    return child_db


def import_child_db(db, parent: models.RoadmapTask, spec: dict) -> dict:
    child_db = ensure_child_db(db, parent, spec)

    created = 0
    existing_rows = roadmap_service.list_child_rows(db, child_db.id)
    seq = max((row.seq or 0 for row in existing_rows), default=0)
    # 제목을 편집한 행도 원본 목차로 식별한다. 같은 제목이 여러 번 나올 수 있다.
    existing_counts: dict[str, int] = {}
    for existing in existing_rows:
        try:
            original = json.loads(existing.raw_json or "{}")
        except ValueError:
            original = {}
        title = row_title(original) if isinstance(original, dict) else ""
        key = title or existing.title
        existing_counts[key] = existing_counts.get(key, 0) + 1
    for folder, prefix, label in spec["sources"]:
        path = find_csv(folder, prefix)
        for row in read_csv(path):
            title = row_title(row)
            if not title:
                continue
            if existing_counts.get(title, 0):
                existing_counts[title] -= 1
                continue

            start_time = parse_datetime_value(row.get("실제 시작일 (비워둠)"))
            end_time = parse_datetime_value(row.get("실제 종료일 (비워둠)"))
            # 일부 원본 행은 종료 시각이 시작보다 이르게 기록돼 있다.
            # 원문은 raw_json에 남기고, 유효하지 않은 종료값은 일정 계산에서 제외한다.
            if start_time and end_time and end_time < start_time:
                end_time = None
            seq += 1
            if label:
                title = f"[{label}] {title}"

            db.add(
                models.ChildRow(
                    child_db_id=child_db.id,
                    seq=seq,
                    title=title,
                    start_time=start_time,
                    end_time=end_time,
                    done=row_done(row, end_time),
                    raw_json=json.dumps(row, ensure_ascii=False),
                )
            )
            created += 1

    db.commit()
    child_times = (
        db.query(models.ChildRow.start_time, models.ChildRow.end_time)
        .filter(models.ChildRow.child_db_id == child_db.id)
        .all()
    )
    valid_starts = [start_time for start_time, _ in child_times if start_time is not None]
    valid_ends = [end_time for _, end_time in child_times if end_time is not None]
    parent.actual_start = min(valid_starts).date() if valid_starts else parent.actual_start
    if child_times and all(end_time is not None for _, end_time in child_times):
        parent.actual_end = max(valid_ends).date() if valid_ends else parent.actual_end
    elif valid_starts:
        # 목차에 시작 기록이 있으면 메인 일정은 진행 중이며 아직 종료되지 않은 것이다.
        parent.actual_end = None
        parent.done = False
        parent.status = "in_progress"
    db.commit()
    status = roadmap_service.recompute_parent(db, child_db.id, start_next=False)

    return {
        "name": spec["name"],
        "created": created,
        "parent_id": parent.id,
        "filled_end": status["filled_end"],
        "total": status["total"],
        "parent_done": status["parent_done"],
    }


def run() -> None:
    backup()
    init_db()

    with SessionLocal() as db:
        orphans = cleanup_orphan_rows(db)
        removed = cleanup_auto_parents(db)
        main = import_main_roadmap(db)

        print("=" * 64)
        print("DATABASE 폴더 가져오기")
        print("=" * 64)
        print(f"고아 자식 행 정리: {orphans}개")
        print(f"이전 자동 생성 메인 일정 정리: {removed}개")
        print(
            f"통합 로드맵: 원본 {main['rows']}행 / 신규 {main['created']} / 갱신 {main['updated']}"
        )

        for spec in CHILD_SPECS:
            parent = (
                db.query(models.RoadmapTask)
                .filter(
                    models.RoadmapTask.source_path == MAIN_SOURCE,
                    models.RoadmapTask.source_row == spec["parent_row"],
                )
                .first()
            )
            if parent is None:
                print(f"- {spec['name']}: 연결할 메인 일정이 없어 건너뜀")
                continue
            result = import_child_db(db, parent, spec)
            print(
                f"- {result['name']}: {result['created']}행"
                f" (메인 #{result['parent_id']}, 종료 입력 {result['filled_end']}/{result['total']}"
                f"{', 메인 완료' if result['parent_done'] else ''})"
            )


if __name__ == "__main__":
    run()
