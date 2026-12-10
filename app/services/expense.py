from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.expense import Expense
from app.schemas.expense import ExpenseCreate, ExpenseUpdate
from app.services.category import get_category


class ExpenseCategoryNotFoundError(Exception):
    """Категория отсутствует или недоступна пользователю"""


def get_expenses(db: Session, user_id: int, *, date_from: date | None = None, date_to: date | None = None,
                 category_id: int | None = None) -> list[Expense]:
    category = (
        select(Expense)
        .where(Expense.user_id == user_id)
    )

    if date_from is not None:
        category = category.where(Expense.spent_at >= date_from)

    if date_to is not None:
        category = category.where(Expense.spent_at <= date_to)

    if category_id is not None:
        category = category.where(Expense.category_id == category_id)

    category = category.order_by(Expense.spent_at.desc(), Expense.id.desc())

    response = db.scalars(category).all()

    return list(response)


def get_expense(db: Session, user_id: int, expense_id: int) -> Expense | None:
    category = (
        select(Expense)
        .where(Expense.user_id == user_id, Expense.id == expense_id)
    )
    return db.scalar(category)


def create_expense(db: Session, user_id: int, data: ExpenseCreate) -> Expense:
    response = get_category(db, user_id, data.category_id)

    if response is None:
        raise ExpenseCategoryNotFoundError

    expense = Expense(
        user_id=user_id,
        category_id=data.category_id,
        amount=data.amount,
        spent_at=data.spent_at,
        description=data.description
    )
    db.add(expense)
    db.commit()
    db.refresh(expense)

    return expense


def update_expense(db: Session, user_id: int, expense_id: int, data: ExpenseUpdate) -> Expense | None:
    expense = get_expense(db, user_id, expense_id)
    if expense is None:
        return None

    category = get_category(db, user_id, data.category_id)

    if category is None:
        raise ExpenseCategoryNotFoundError

    expense.category_id = data.category_id
    expense.amount = data.amount
    expense.spent_at = data.spent_at
    expense.description = data.description

    db.commit()
    db.refresh(expense)

    return expense


def delete_expense(db: Session, user_id: int, expense_id: int) -> bool:
    expense = get_expense(db, user_id, expense_id)
    if expense is None:
        return False

    db.delete(expense)
    db.commit()

    return True
