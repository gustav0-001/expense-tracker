from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser
from app.schemas.category import CategoryCreate, CategoryRead, CategoryUpdate
from app.services.category import (
    CategoryAlreadyExistsError,
    CategoryHasExpensesError,
    create_category,
    delete_category,
    get_categories,
    get_category,
    update_category,
)

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryRead])
def list_categories(current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    return get_categories(db, current_user.id)


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def add_category(data: CategoryCreate, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    try:
        return create_category(db, current_user.id, data.name, data.is_income)
    except CategoryAlreadyExistsError:
        raise HTTPException(status_code=409, detail="Category already exists")


@router.get("/{category_id}", response_model=CategoryRead)
def read_category(category_id: int, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    category = get_category(db, current_user.id, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.put("/{category_id}", response_model=CategoryRead)
def rename_category(
    category_id: int, data: CategoryUpdate, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
):
    try:
        category = update_category(db, current_user.id, category_id, data.name)
    except CategoryAlreadyExistsError:
        raise HTTPException(status_code=409, detail="Category already exists")
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_category(
    category_id: int, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)], force: bool = False
):
    try:
        deleted = delete_category(db, current_user.id, category_id, force=force)
    except CategoryHasExpensesError as error:
        raise HTTPException(
            status_code=409,
            detail=f"Category has {error.expenses_count} records. "
            "Repeat the request with force=true to delete them as well",
        )
    if not deleted:
        raise HTTPException(status_code=404, detail="Category not found")
