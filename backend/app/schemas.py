from datetime import date, datetime, time
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

SubjectText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
TitleText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class StudyLogBase(BaseModel):
    date: date
    subject: SubjectText
    minutes: int = Field(gt=0, le=1440)
    memo: str = Field(default="", max_length=1000)
    start_time: time | None = None
    end_time: time | None = None
    roadmap_task_id: int | None = None
    child_row_id: int | None = None

    @model_validator(mode="after")
    def validate_time_range(self):
        if (self.start_time is None) != (self.end_time is None):
            raise ValueError("시작 시간과 종료 시간은 함께 입력해 주세요")
        if self.start_time is not None and self.end_time <= self.start_time:
            raise ValueError("종료 시간은 시작 시간보다 이후여야 합니다")
        return self


class StudyLogOut(StudyLogBase):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class TodoCreate(BaseModel):
    date: date
    title: TitleText


class TodoUpdate(BaseModel):
    title: TitleText | None = None
    done: bool | None = None


class TodoOut(TodoCreate):
    id: int
    done: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class SubjectStat(BaseModel):
    subject: str
    minutes: int


class DayStat(BaseModel):
    date: date
    minutes: int


class StatsOut(BaseModel):
    today_minutes: int
    week_minutes: int
    total_minutes: int
    streak: int
    by_subject: list[SubjectStat]
    last_7_days: list[DayStat]
    selected_period: Literal["week", "month", "year", "total"] = "total"
    selected_period_minutes: int = 0


# ---------- 메인 로드맵 + 자식 DB ----------

class RoadmapTaskBase(BaseModel):
    tag: str | None = None
    subject: str | None = None
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    scheduled_start: date | None = None
    scheduled_end: date | None = None
    number: float | None = None
    predicted_end: date | None = None
    prev_task_id: int | None = None
    next_task_id: int | None = None


class RoadmapTaskCreate(RoadmapTaskBase):
    actual_start: date | None = None
    actual_end: date | None = None
    done: bool = False


class RoadmapTaskUpdate(BaseModel):
    tag: str | None = None
    subject: str | None = None
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)] | None = None
    scheduled_start: date | None = None
    scheduled_end: date | None = None
    actual_start: date | None = None
    actual_end: date | None = None
    done: bool | None = None
    status: str | None = None
    number: float | None = None
    predicted_end: date | None = None
    prev_task_id: int | None = None
    next_task_id: int | None = None


class RoadmapTaskOut(RoadmapTaskBase):
    id: int
    actual_start: date | None = None
    actual_end: date | None = None
    child_last_end_time: datetime | None = None
    done: bool
    status: str
    child_db_id: int | None = None
    source_path: str | None = None
    source_row: int | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChildDbCreate(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] | None = None
    kind: str = "lectures"


class ChildDbOut(BaseModel):
    id: int
    name: str
    parent_task_id: int | None = None
    kind: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ChildRowBase(BaseModel):
    seq: int | None = None
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    start_time: datetime | None = None
    end_time: datetime | None = None
    done: bool = False

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.start_time is not None and self.end_time is not None and self.end_time < self.start_time:
            raise ValueError("종료 시간은 시작 시간보다 이후여야 합니다")
        return self


class ChildRowCreate(ChildRowBase):
    pass


class ChildRowUpdate(BaseModel):
    seq: int | None = None
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)] | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    done: bool | None = None


class ChildRowOut(ChildRowBase):
    id: int
    child_db_id: int

    model_config = {"from_attributes": True}


class RoadmapOptionTask(BaseModel):
    id: int
    tag: str | None = None
    title: str
    done: bool
    status: str
    child_db_id: int | None = None
    child_rows: list[ChildRowOut] = Field(default_factory=list)


class StudyPlanCreate(BaseModel):
    child_row_id: int


class ProblemSolvingPlanCreate(BaseModel):
    title: TitleText
    memo: str = Field(default="", max_length=1000)


class PlanTimesUpdate(BaseModel):
    actual_start: datetime | None
    actual_end: datetime | None

    @model_validator(mode="after")
    def validate_time_range(self):
        if self.actual_end is not None and self.actual_start is None:
            raise ValueError("종료 시간을 입력하려면 시작 시간도 필요합니다")
        if (
            self.actual_start is not None
            and self.actual_end is not None
            and self.actual_end <= self.actual_start
        ):
            raise ValueError("종료 시간은 시작 시간보다 이후여야 합니다")
        return self


class StudyPlanOut(BaseModel):
    id: int
    kind: str = "roadmap"
    scheduled_date: date
    roadmap_task_id: int | None = None
    roadmap_title: str | None = None
    subject: str | None = None
    child_row_id: int | None = None
    child_db_id: int | None = None
    child_db_name: str | None = None
    seq: int | None = None
    child_title: str
    memo: str = ""
    actual_start: datetime | None = None
    actual_end: datetime | None = None


class ChildDbStatusOut(BaseModel):
    child_db_id: int
    parent_task_id: int | None = None
    total: int
    filled_end: int
    last_end_time: datetime | None = None
    all_end_filled: bool
    parent_done: bool = False
    started_next_task_id: int | None = None


# ---------- 시스템 테이블 쓰기 ----------

class SystemRowIn(BaseModel):
    values: dict[str, Any] = Field(default_factory=dict)


class SystemCellIn(BaseModel):
    column: str
    value: Any = None
