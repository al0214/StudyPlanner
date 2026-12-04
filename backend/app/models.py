from datetime import date, datetime, time

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class StudyLog(Base):
    __tablename__ = "study_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    subject: Mapped[str] = mapped_column(String(100), nullable=False)
    minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    memo: Mapped[str] = mapped_column(String(1000), default="", nullable=False)
    start_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    end_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    roadmap_task_id: Mapped[int | None] = mapped_column(ForeignKey("roadmap_tasks.id"), nullable=True)
    child_row_id: Mapped[int | None] = mapped_column(ForeignKey("child_rows.id"), nullable=True)
    study_plan_id: Mapped[int | None] = mapped_column(ForeignKey("study_plans.id"), nullable=True)
    problem_solving_plan_id: Mapped[int | None] = mapped_column(
        ForeignKey("problem_solving_plans.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)


class Todo(Base):
    __tablename__ = "todos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    done: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)


class DbTable(Base):
    __tablename__ = "db_tables"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    columns: Mapped[list["DbColumn"]] = relationship(
        back_populates="table", cascade="all, delete-orphan", order_by="DbColumn.position"
    )


class DbColumn(Base):
    __tablename__ = "db_columns"
    __table_args__ = (UniqueConstraint("table_id", "name", name="uq_db_column_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    table_id: Mapped[int] = mapped_column(ForeignKey("db_tables.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    type: Mapped[str] = mapped_column(String(20), default="text", nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    table: Mapped["DbTable"] = relationship(back_populates="columns")


class DbRow(Base):
    __tablename__ = "db_rows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    table_id: Mapped[int] = mapped_column(ForeignKey("db_tables.id", ondelete="CASCADE"), index=True, nullable=False)
    data: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)


# ---------- Study Planner 마이그레이션 + 자식 DB 연결 ----------

class RoadmapTask(Base):
    __tablename__ = "roadmap_tasks"
    __table_args__ = (UniqueConstraint("source_path", "source_row", name="uq_roadmap_source"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    tag: Mapped[str | None] = mapped_column(String(200), nullable=True)
    subject: Mapped[str | None] = mapped_column(String(100), nullable=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    scheduled_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    scheduled_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    actual_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    actual_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    done: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="not_started", nullable=False)
    prev_task_id: Mapped[int | None] = mapped_column(ForeignKey("roadmap_tasks.id"), nullable=True)
    next_task_id: Mapped[int | None] = mapped_column(ForeignKey("roadmap_tasks.id"), nullable=True)
    number: Mapped[float | None] = mapped_column(Float, nullable=True)
    predicted_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    # DDL 순환 참조를 피하기 위해 물리 FK 없이 논리적으로만 연결한다.
    child_db_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_row: Mapped[int | None] = mapped_column(Integer, nullable=True)
    raw_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)


class ChildDb(Base):
    __tablename__ = "child_dbs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    parent_task_id: Mapped[int | None] = mapped_column(ForeignKey("roadmap_tasks.id"), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(50), default="lectures", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    rows: Mapped[list["ChildRow"]] = relationship(back_populates="child_db", cascade="all, delete-orphan")


class ChildRow(Base):
    __tablename__ = "child_rows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    child_db_id: Mapped[int] = mapped_column(ForeignKey("child_dbs.id", ondelete="CASCADE"), index=True, nullable=False)
    seq: Mapped[int | None] = mapped_column(Integer, nullable=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    start_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    end_time: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    done: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    raw_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    child_db: Mapped["ChildDb"] = relationship(back_populates="rows")


class Enrollment(Base):
    """Notion '수강 표시' 7개 뷰를 통합한 테이블. 현재 데이터는 0행이다."""

    __tablename__ = "enrollments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    sub_title: Mapped[str | None] = mapped_column(Text, nullable=True)
    actual_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    actual_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    scheduled_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    calendar_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    tag: Mapped[str | None] = mapped_column(String(200), nullable=True)
    memo: Mapped[str | None] = mapped_column(Text, nullable=True)
    done: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_view: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)


class StudyPlan(Base):
    """오늘 공부하기로 지정한 자식 목차와 버튼으로 기록한 실제 시간."""

    __tablename__ = "study_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    roadmap_task_id: Mapped[int] = mapped_column(ForeignKey("roadmap_tasks.id"), index=True, nullable=False)
    child_row_id: Mapped[int] = mapped_column(ForeignKey("child_rows.id"), index=True, nullable=False)
    scheduled_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    actual_start: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    actual_end: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)


class ProblemSolvingPlan(Base):
    """로드맵 목차와 독립적으로 추가한 오늘의 문제 풀이 계획."""

    __tablename__ = "problem_solving_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    scheduled_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    memo: Mapped[str] = mapped_column(String(1000), default="", nullable=False)
    actual_start: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    actual_end: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
