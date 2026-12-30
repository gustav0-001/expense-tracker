from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.engine import row
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser
from app.schemas.stats import CategoryStats, MonthlyStats
from app.services.stats import get_month_by_category, get_month_summary, get_month_income_summary, get_month_income_by_category

router = APIRouter(prefix="/stats", tags=["stats"])


def _to_stats(rows) -> list[CategoryStats]:
    return [
        CategoryStats(category_id=row.category_id, category_name=row.category_name, total=row.total, count=row.count)
        for row in rows
    ]

@router.get("/monthly", response_model=MonthlyStats)
def monthly_stats(
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    year: Annotated[int, Query(ge=2000, le=2100)],
    month: Annotated[int, Query(ge=1, le=12)],
):
    total, count = get_month_summary(db, current_user.id, year, month)
    income_total, income_count = get_month_income_summary(db, current_user.id, year, month)
    by_category = _to_stats(get_month_by_category(db, current_user.id, year, month))
    income_by_category = _to_stats(get_month_income_by_category(db, current_user.id, year, month))


    return MonthlyStats(
        year=year,
        month=month,
        total=total,
        count=count,
        by_category=by_category,
        income_total=income_total,
        income_count=income_count,
        balance=income_total - total,
        income_by_category=income_by_category,
    )
