from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

NameText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]

ColumnType = Literal["text", "number", "date", "time_range", "checkbox"]
COLUMN_TYPES = {"text", "number", "date", "time_range", "checkbox"}


class DbColumnCreate(BaseModel):
    name: NameText
    type: ColumnType = "text"


class DbColumnUpdate(BaseModel):
    name: NameText


class DbColumnOut(BaseModel):
    id: int
    name: str
    type: str
    position: int

    model_config = {"from_attributes": True}


class DbTableCreate(BaseModel):
    name: NameText
    columns: list[DbColumnCreate] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_columns(self):
        names = [column.name.strip() for column in self.columns]
        if len(names) != len(set(names)):
            raise ValueError("컬럼 이름은 중복될 수 없습니다")
        return self


class DbTableRename(BaseModel):
    name: NameText


class DbTableOut(BaseModel):
    id: int
    name: str
    created_at: datetime
    columns: list[DbColumnOut] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class DbRowIn(BaseModel):
    data: dict[str, Any] = Field(default_factory=dict)


class DbRowOut(BaseModel):
    id: int
    table_id: int
    data: dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
