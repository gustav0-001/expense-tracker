from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser
from app.schemas.stats import MonthlyStats
from app.services.stats import get_month_summary

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/monthly", response_model=MonthlyStats)
def monthly_stats(
        current_user: CurrentUser,
        db: Annotated[Session, Depends(get_db)],
        year: Annotated[int, Query(ge=2000, le=2100)],
        month: Annotated[int, Query(ge=1, le=12)],
):
    total, count = get_month_summary(db, current_user.id, year, month)

    return MonthlyStats(year=year, month=month, total=total, count=count)
