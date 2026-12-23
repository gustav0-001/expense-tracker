from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser
from app.schemas.expense import ExpenseCreate, ExpenseRead, ExpenseUpdate
from app.services.expense import (
    ExpenseCategoryNotFoundError,
    NotExpenseCategoryError,
    create_expense,
    delete_expense,
    get_expense,
    get_expenses,
    update_expense,
)

router = APIRouter(prefix="/expenses", tags=["expenses"])


@router.get("", response_model=list[ExpenseRead])
def list_expenses(
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
    date_from: date | None = None,
    date_to: date | None = None,
    category_id: Annotated[int | None, Query(gt=0)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    if date_from is not None and date_to is not None:
        if date_from > date_to:
            raise HTTPException(status_code=422, detail="date_from must be on or before date_to")

    response = get_expenses(
        db, current_user.id, date_from=date_from, date_to=date_to, category_id=category_id, limit=limit, offset=offset
    )
    return response


@router.post("", response_model=ExpenseRead, status_code=status.HTTP_201_CREATED)
def add_expense(
    data: ExpenseCreate,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
):
    try:
        expense = create_expense(
            db,
            current_user.id,
            category_id=data.category_id,
            amount=data.amount,
            spent_at=data.spent_at,
            description=data.description,
        )
        return expense
    except ExpenseCategoryNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    except NotExpenseCategoryError:
        raise HTTPException(status_code=400, detail="Category is not an expense category")


@router.get("/{expense_id}", response_model=ExpenseRead)
def read_expense(expense_id: int, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    expense = get_expense(db, current_user.id, expense_id)

    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")

    return expense


@router.put("/{expense_id}", response_model=ExpenseRead)
def replace_expense(
    expense_id: int,
    data: ExpenseUpdate,
    current_user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
):
    try:
        expense = update_expense(
            db,
            current_user.id,
            expense_id,
            category_id=data.category_id,
            amount=data.amount,
            spent_at=data.spent_at,
            description=data.description,
        )
        if expense is None:
            raise HTTPException(status_code=404, detail="Expense not found")
    except ExpenseCategoryNotFoundError:
        raise HTTPException(status_code=404, detail="Category not found")
    except NotExpenseCategoryError:
        raise HTTPException(status_code=400, detail="Category is not an expense category")

    return expense


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_expense(expense_id: int, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    response = delete_expense(db, current_user.id, expense_id)
    if not response:
        raise HTTPException(status_code=404, detail="Expense not found")
