from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.expense import Expense
from app.models.income import Income


def month_range(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return start, end


def _date_column(model):
    return Income.received_at if model is Income else Expense.spent_at


def get_month_summary(db: Session, user_id: int, year: int, month: int, model=Expense) -> tuple[Decimal, int]:
    start, end = month_range(year, month)
    date_column = _date_column(model)
    stmt = select(func.sum(model.amount), func.count()).where(
        model.user_id == user_id,
        date_column >= start,
        date_column < end,
    )

    total, count = db.execute(stmt).one()

    if total is None:
        total = Decimal("0.00")

    return total, count


def get_month_by_category(db: Session, user_id: int, year: int, month: int, model=Expense) -> list:
    start, end = month_range(year, month)
    date_column = _date_column(model)

    stmt = (
        select(
            Category.id.label("category_id"),
            Category.name.label("category_name"),
            func.sum(model.amount).label("total"),
            func.count().label("count"),
        )
        .select_from(model)
        .join(Category, Category.id == model.category_id)
        .where(model.user_id == user_id, date_column >= start, date_column < end)
        .group_by(Category.id, Category.name)
        .order_by(func.sum(model.amount).desc(), Category.name)
    )

    return list(db.execute(stmt).all())


def get_month_income_summary(db: Session, user_id: int, year: int, month: int) -> tuple[Decimal, int]:
    return get_month_summary(db, user_id, year, month, Income)


def get_month_income_by_category(db: Session, user_id: int, year: int, month: int) -> list:
    return get_month_by_category(db, user_id, year, month, Income)
