from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.income import Income
from app.services.category import get_category


class IncomeCategoryNotFoundError(Exception):
    """Категория отсутствует или недоступна пользователю"""


class NotIncomeCategoryError(Exception):
    """Это не категория доходов"""


def get_incomes(
    db: Session,
    user_id: int,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    category_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Income]:
    stmt = select(Income).where(Income.user_id == user_id)

    if date_from is not None:
        stmt = stmt.where(Income.received_at >= date_from)

    if date_to is not None:
        stmt = stmt.where(Income.received_at <= date_to)

    if category_id is not None:
        stmt = stmt.where(Income.category_id == category_id)

    stmt = stmt.order_by(Income.received_at.desc(), Income.id.desc())
    stmt = stmt.limit(limit).offset(offset)

    response = db.scalars(stmt).all()

    return list(response)


def get_income(
    db: Session,
    user_id: int,
    income_id: int,
) -> Income | None:
    stmt = select(Income).where(Income.user_id == user_id, Income.id == income_id)
    return db.scalar(stmt)


def create_income(
    db: Session, user_id: int, *, category_id: int, amount: Decimal, received_at: date, description: str | None
) -> Income:
    category = get_category(db, user_id, category_id)

    if category is None:
        raise IncomeCategoryNotFoundError

    if not category.is_income:
        raise NotIncomeCategoryError

    income = Income(
        user_id=user_id, category_id=category_id, amount=amount, received_at=received_at, description=description
    )

    db.add(income)
    db.commit()
    db.refresh(income)

    return income


def update_income(
    db: Session,
    user_id: int,
    income_id: int,
    *,
    category_id: int,
    amount: Decimal,
    received_at: date,
    description: str | None,
) -> Income | None:
    income = get_income(db, user_id, income_id)

    if income is None:
        return None

    category = get_category(db, user_id, category_id)

    if category is None:
        raise IncomeCategoryNotFoundError

    if not category.is_income:
        raise NotIncomeCategoryError

    income.category_id = category_id
    income.amount = amount
    income.received_at = received_at
    income.description = description

    db.commit()
    db.refresh(income)

    return income


def delete_income(db: Session, user_id: int, income_id: int) -> bool:
    income = get_income(db, user_id, income_id)
    if income is None:
        return False

    db.delete(income)
    db.commit()

    return True
