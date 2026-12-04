from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import schemas
from ..database import get_db
from ..services import stats as stats_service

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("", response_model=schemas.StatsOut)
def get_stats(
    today: date | None = None,
    period: Literal["week", "month", "year", "total"] = "total",
    db: Session = Depends(get_db),
):
    return stats_service.build_stats(db, today or date.today(), period)
