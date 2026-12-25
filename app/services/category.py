from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.expense import Expense
from app.models.income import Income


class CategoryAlreadyExistsError(Exception):
    """У пользователя уже есть категория с таким названием"""


class CategoryHasExpensesError(Exception):
    def __init__(self, expenses_count: int):
        super().__init__(f"Category has {expenses_count} expenses")
        self.expenses_count = expenses_count


def get_categories(db: Session, user_id: int) -> list[Category]:
    stmt = select(Category).where(Category.user_id == user_id).order_by(Category.name)
    response = db.scalars(stmt).all()
    return list(response)


def get_category(db: Session, user_id: int, category_id: int) -> Category | None:
    stmt = select(Category).where(Category.id == category_id, Category.user_id == user_id)
    return db.scalar(stmt)


# stmt == statement 'запрос'
def _name_taken(db: Session, user_id: int, name: str, is_income: bool, exclude_id: int | None = None) -> bool:
    stmt = select(Category).where(
        Category.user_id == user_id, Category.is_income == is_income, func.lower(Category.name) == name.lower()
    )
    if exclude_id is not None:
        stmt = stmt.where(Category.id != exclude_id)
    return db.scalar(stmt) is not None


def create_category(db: Session, user_id: int, name: str, is_income: bool = False) -> Category:
    if _name_taken(db, user_id, name, is_income):
        raise CategoryAlreadyExistsError

    category = Category(user_id=user_id, name=name, is_income=is_income)
    db.add(category)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise CategoryAlreadyExistsError
    db.refresh(category)
    return category


def update_category(db: Session, user_id: int, category_id: int, name: str) -> Category | None:
    category = get_category(db, user_id, category_id)
    if category is None:
        return None

    if _name_taken(db, user_id, name, category.is_income, exclude_id=category_id):
        raise CategoryAlreadyExistsError

    category.name = name
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise CategoryAlreadyExistsError
    db.refresh(category)
    return category


def delete_category(db: Session, user_id: int, category_id: int, force: bool = False) -> bool:
    category = get_category(db, user_id, category_id)
    if category is None:
        return False
    if not force:
        record_model = Income if category.is_income else Expense
        stmt = select(func.count()).select_from(record_model).where(record_model.category_id == category.id)
        expenses_count = db.scalar(stmt)
        if expenses_count > 0:
            raise CategoryHasExpensesError(expenses_count)
    db.delete(category)
    db.commit()
    return True
