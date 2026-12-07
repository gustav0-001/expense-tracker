from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.category import Category


class CategoryAlreadyExistsError(Exception):
    """У пользователя уже есть категория с таким названием"""


def get_categories(db: Session, user_id: int) -> list[Category]:
    stmt = select(Category).where(Category.user_id == user_id).order_by(Category.name)
    response = db.scalars(stmt).all()
    return list(response)


def get_category(db: Session, user_id: int, category_id: int) -> Category | None:
    stmt = select(Category).where(Category.id == category_id, Category.user_id == user_id)
    return db.scalar(stmt)


# stmt == statement 'запрос'
def _name_taken(db: Session, user_id: int, name: str,
                exclude_id: int | None = None) -> bool:
    stmt = select(Category).where(Category.user_id == user_id, func.lower(Category.name) == name.lower())
    if exclude_id is not None:
        stmt = stmt.where(Category.id != exclude_id)
    return db.scalar(stmt) is not None


def create_category(db: Session, user_id: int, name: str) -> Category:
    if _name_taken(db, user_id, name):
        raise CategoryAlreadyExistsError

    category = Category(user_id=user_id, name=name)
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

    if _name_taken(db, user_id, name, exclude_id=category_id):
        raise CategoryAlreadyExistsError

    category.name = name
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise CategoryAlreadyExistsError
    db.refresh(category)
    return category


def delete_category(db: Session, user_id: int, category_id: int) -> bool:
    category = get_category(db, user_id, category_id)
    if category is None:
        return False
    db.delete(category)
    db.commit()
    return True
