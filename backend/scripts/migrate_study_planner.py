"""mi/HOME/Study Planner 데이터를 SQLite로 마이그레이션한다.

대상
- 메인 로드맵 CSV (Study Planner 루트의 CSV 1개)
- 수강 표시/ 안의 CSV 7개 (현재 0행, 스키마만 유지)

제외
- 공부 일기, 고정 지출, 그 밖의 mi 폴더

사용 예:
    poetry run python -m backend.scripts.migrate_study_planner --dry-run
    poetry run python -m backend.scripts.migrate_study_planner
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import unicodedata
from pathlib import Path

from backend.app import models, schemas  # noqa: F401 - 모델 등록
from backend.app.config import BACKEND_DIR
from backend.app.database import Base, SessionLocal, engine
from backend.app.services import roadmap
from backend.scripts.backup_db import backup

SOURCE_DIR = BACKEND_DIR.parent / "mi" / "HOME" / "Study Planner"

LINK_SUFFIX = re.compile(r"\s*\((?:DATABASE|HOME|Study Planner|Backup|Trash)/[^)]*\)\s*$")
DATE_PATTERN = re.compile(r"(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일")
ISO_PATTERN = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")


def nfc(value: str | None) -> str:
    return unicodedata.normalize("NFC", value or "").strip()


def strip_link(value: str | None) -> str:
    text = nfc(value)
    text = LINK_SUFFIX.sub("", text)
    return text.strip()


def parse_date(value: str | None):
    text = nfc(value)
    if not text:
        return None
    match = DATE_PATTERN.search(text)
    if match:
        year, month, day = (int(part) for part in match.groups())
        try:
            from datetime import date

            return date(year, month, day)
        except ValueError:
            return None
    match = ISO_PATTERN.match(text)
    if match:
        year, month, day = (int(part) for part in match.groups())
        try:
            from datetime import date

            return date(year, month, day)
        except ValueError:
            return None
    return None


def parse_schedule(value: str | None):
    text = nfc(value)
    if not text:
        return None, None
    parts = re.split(r"\s*(?:→|->|~)\s*", text)
    if len(parts) >= 2:
        return parse_date(parts[0]), parse_date(parts[1])
    return parse_date(parts[0]), None


def parse_bool(value: str | None) -> bool:
    return nfc(value).lower() in {"yes", "true", "1", "y", "완료", "예"}


def parse_number(value: str | None):
    text = nfc(value).replace(",", "").replace("₩", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return [
            {nfc(key): nfc(value) for key, value in row.items() if key is not None}
            for row in reader
        ]


def subject_from_tag(tag: str) -> str | None:
    text = nfc(tag)
    text = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", "", text).strip()
    if not text:
        return None
    return text.split("/")[0].strip()


def main_roadmap_csv() -> Path | None:
    candidates = sorted(
        path for path in SOURCE_DIR.glob("*.csv") if not path.name.endswith("_all.csv")
    )
    return candidates[0] if candidates else None


def import_roadmap(db, source: Path, dry_run: bool) -> dict:
    rows = read_csv(source)
    source_path = str(source.relative_to(BACKEND_DIR.parent))
    created = skipped = 0

    for index, row in enumerate(rows, start=1):
        existing = (
            db.query(models.RoadmapTask)
            .filter(
                models.RoadmapTask.source_path == source_path,
                models.RoadmapTask.source_row == index,
            )
            .first()
        )
        if existing is not None:
            skipped += 1
            continue

        title = nfc(row.get("주차별 세부 목표 및 교재 목차 (TOC)"))
        if not title:
            continue

        # 통합 로드맵/다른 경로로 이미 가져온 같은 제목은 중복 추가하지 않는다.
        if db.query(models.RoadmapTask).filter(models.RoadmapTask.title == title).first():
            skipped += 1
            continue

        tag = nfc(row.get("태그")) or None
        scheduled_start, scheduled_end = parse_schedule(row.get("예정 일정"))
        actual_start = parse_date(row.get("실제 시작일 (비워둠)"))
        actual_end = parse_date(row.get("실제 종료일 (비워둠)"))
        done = parse_bool(row.get("완료 상태"))
        status = "done" if done else ("in_progress" if actual_start else "not_started")

        task = models.RoadmapTask(
            tag=tag,
            subject=subject_from_tag(tag),
            title=title,
            scheduled_start=scheduled_start,
            scheduled_end=scheduled_end,
            actual_start=actual_start,
            actual_end=actual_end,
            done=done,
            status=status,
            number=parse_number(row.get("숫자")),
            predicted_end=parse_date(row.get("예상 종료 일정")),
            source_path=source_path,
            source_row=index,
            raw_json=json.dumps(row, ensure_ascii=False),
        )
        created += 1
        if not dry_run:
            db.add(task)

    if not dry_run:
        db.commit()
        link_dependencies(db, source_path)
        db.commit()

    return {"file": source_path, "rows": len(rows), "created": created, "skipped": skipped}


def link_dependencies(db, source_path: str) -> int:
    """선행/후속 작업 텍스트를 같은 파일 안의 제목과 2-pass로 연결한다."""
    tasks = (
        db.query(models.RoadmapTask)
        .filter(models.RoadmapTask.source_path == source_path)
        .order_by(models.RoadmapTask.id)
        .all()
    )
    by_title: dict[str, models.RoadmapTask] = {}
    for task in tasks:
        by_title.setdefault(nfc(task.title), task)

    linked = 0
    for task in tasks:
        raw = json.loads(task.raw_json or "{}")
        prev_title = strip_link(raw.get("선행 작업"))
        next_title = strip_link(raw.get("후속 작업"))
        prev = by_title.get(prev_title)
        nxt = by_title.get(next_title)
        changed = False
        if prev is not None and prev.id != task.id and task.prev_task_id is None:
            task.prev_task_id = prev.id
            changed = True
        if nxt is not None and nxt.id != task.id and task.next_task_id is None:
            task.next_task_id = nxt.id
            changed = True
        if changed:
            linked += 1
    return linked


def import_enrollments(db, dry_run: bool) -> dict:
    folder = SOURCE_DIR / "수강 표시"
    files = sorted(path for path in folder.glob("*.csv") if not path.name.endswith("_all.csv"))
    created = 0
    for path in files:
        source_view = str(path.relative_to(BACKEND_DIR.parent))
        already = (
            db.query(models.Enrollment)
            .filter(models.Enrollment.source_view == source_view)
            .count()
        )
        if already:
            continue
        for row in read_csv(path):
            title = nfc(row.get("목차") or row.get("주차별 세부 목표 및 교재 목차 (TOC)"))
            if not title:
                continue
            enrollment = models.Enrollment(
                title=title,
                sub_title=nfc(row.get("세부 목차")) or None,
                actual_start=parse_date(row.get("실제 시작일 (비워둠)")),
                actual_end=parse_date(row.get("실제 종료일 (비워둠)")),
                scheduled_start=parse_date(row.get("예정 시작 날짜")),
                calendar_date=parse_date(row.get("캘린더에서 보이는 날짜")),
                tag=nfc(row.get("태그")) or None,
                memo=nfc(row.get("비고")) or None,
                done=parse_bool(row.get("수강 여부")),
                source_view=source_view,
                raw_json=json.dumps(row, ensure_ascii=False),
            )
            created += 1
            if not dry_run:
                db.add(enrollment)
    if not dry_run:
        db.commit()
    return {"views": len(files), "created": created}


def run(source_dir: Path, dry_run: bool = False) -> None:
    source = main_roadmap_csv() if source_dir == SOURCE_DIR else None
    if source_dir != SOURCE_DIR:
        candidates = sorted(
            path for path in source_dir.glob("*.csv") if not path.name.endswith("_all.csv")
        )
        source = candidates[0] if candidates else None

    if source is None:
        raise SystemExit(f"메인 로드맵 CSV를 찾지 못했습니다: {source_dir}")

    print("=" * 60)
    print("Study Planner 마이그레이션" + (" (드라이런)" if dry_run else ""))
    print("=" * 60)

    if not dry_run:
        backup()

    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        report = import_roadmap(db, source, dry_run)
        enrollments = import_enrollments(db, dry_run)

    print(f"메인 로드맵: {report['file']}")
    print(f"  원본 행 {report['rows']} / 신규 {report['created']} / 건너뜀 {report['skipped']}")
    print(f"수강 표시: 뷰 {enrollments['views']}개 / 신규 {enrollments['created']}")
    print("마이그레이션 완료" if not dry_run else "드라이런 완료 (행 데이터는 변경하지 않음)")


def cli() -> None:
    parser = argparse.ArgumentParser(description="Study Planner CSV 마이그레이션")
    parser.add_argument(
        "--source",
        type=Path,
        default=SOURCE_DIR,
        help="Study Planner 폴더 경로",
    )
    parser.add_argument("--dry-run", action="store_true", help="DB를 변경하지 않고 건수만 확인")
    args = parser.parse_args()
    run(args.source, dry_run=args.dry_run)


if __name__ == "__main__":
    cli()
