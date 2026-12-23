from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.expense import Expense
from app.services.category import get_category


class ExpenseCategoryNotFoundError(Exception):
    """Категория отсутствует или недоступна пользователю"""


class IsNotExpenseCategory(Exception):
    """Это не категория расходов"""


def get_expenses(
    db: Session,
    user_id: int,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    category_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Expense]:
    stmt = select(Expense).where(Expense.user_id == user_id)

    if date_from is not None:
        stmt = stmt.where(Expense.spent_at >= date_from)

    if date_to is not None:
        stmt = stmt.where(Expense.spent_at <= date_to)

    if category_id is not None:
        stmt = stmt.where(Expense.category_id == category_id)

    stmt = stmt.order_by(Expense.spent_at.desc(), Expense.id.desc())
    stmt = stmt.limit(limit).offset(offset)

    response = db.scalars(stmt).all()

    return list(response)


def get_expense(db: Session, user_id: int, expense_id: int) -> Expense | None:
    stmt = select(Expense).where(Expense.user_id == user_id, Expense.id == expense_id)
    return db.scalar(stmt)


def create_expense(
    db: Session, user_id: int, *, category_id: int, amount: Decimal, spent_at: date, description: str | None
) -> Expense:
    category = get_category(db, user_id, category_id)

    if category is None:
        raise ExpenseCategoryNotFoundError

    if category.is_income is False:
        expense = Expense(
            user_id=user_id, category_id=category_id, amount=amount, spent_at=spent_at, description=description
        )
        db.add(expense)
        db.commit()
        db.refresh(expense)

        return expense
    raise IsNotExpenseCategory


def update_expense(
    db: Session,
    user_id: int,
    expense_id: int,
    *,
    category_id: int,
    amount: Decimal,
    spent_at: date,
    description: str | None = None,
) -> Expense | None:
    expense = get_expense(db, user_id, expense_id)
    if expense is None:
        return None

    category = get_category(db, user_id, category_id)

    if category is None:
        raise ExpenseCategoryNotFoundError

    if category.is_income is False:
        expense.category_id = category_id
        expense.amount = amount
        expense.spent_at = spent_at
        expense.description = description

        db.commit()
        db.refresh(expense)

        return expense
    raise IsNotExpenseCategory


def delete_expense(db: Session, user_id: int, expense_id: int) -> bool:
    expense = get_expense(db, user_id, expense_id)
    if expense is None:
        return False

    db.delete(expense)
    db.commit()

    return True
