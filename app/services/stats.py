from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.expense import Expense


def month_range(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def get_month_summary(db: Session, user_id: int, year: int, month: int) -> tuple[Decimal, int]:
    start, end = month_range(year, month)
    stmt = select(func.sum(Expense.amount), func.count()).where(
        Expense.user_id == user_id,
        Expense.spent_at >= start,
        Expense.spent_at < end,
    )

    total, count = db.execute(stmt).one()

    if total is None:
        total = Decimal("0.00")

    return total, count


def get_month_by_category(db: Session, user_id: int, year: int, month: int) -> list:
    start, end = month_range(year, month)

    stmt = (
        select(
            Category.id.label("category_id"),
            Category.name.label("category_name"),
            func.sum(Expense.amount).label("total"),
            func.count().label("count"),
        )
        .select_from(Expense)
        .join(Category, Category.id == Expense.category_id)
        .where(Expense.user_id == user_id, Expense.spent_at >= start, Expense.spent_at < end)
        .group_by(Category.id, Category.name)
        .order_by(func.sum(Expense.amount).desc(), Category.name)
    )

    return list(db.execute(stmt).all())
