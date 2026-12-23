from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser
from app.schemas.income import IncomeCreate, IncomeRead, IncomeUpdate
from app.services.income import (
    IncomeCategoryNotFoundError,
    NotIncomeCategoryError,
    create_income,
    delete_income,
    get_income,
    get_incomes,
    update_income,
)

router = APIRouter(prefix="/incomes", tags=["incomes"])


@router.get("", response_model=list[IncomeRead])
def list_incomes(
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

    response = get_incomes(
        db, current_user.id, date_from=date_from, date_to=date_to, category_id=category_id, limit=limit, offset=offset
    )

    return response


@router.post("", response_model=IncomeRead, status_code=status.HTTP_201_CREATED)
def add_income(data: IncomeCreate, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    try:
        income = create_income(
            db,
            current_user.id,
            category_id=data.category_id,
            amount=data.amount,
            received_at=data.received_at,
            description=data.description,
        )
        return income
    except IncomeCategoryNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    except NotIncomeCategoryError:
        raise HTTPException(status_code=400, detail="Category is not an income category")


@router.get("/{income_id}", response_model=IncomeRead)
def read_income(income_id: int, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    income = get_income(db, current_user.id, income_id)

    if income is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Income not found")

    return income


@router.put("/{income_id}", response_model=IncomeRead)
def replace_income(
    income_id: int, data: IncomeUpdate, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]
):
    try:
        income = update_income(
            db,
            current_user.id,
            income_id,
            category_id=data.category_id,
            amount=data.amount,
            received_at=data.received_at,
            description=data.description,
        )

        if income is None:
            raise HTTPException(status_code=404, detail="Income not found")
    except IncomeCategoryNotFoundError:
        raise HTTPException(status_code=404, detail="Category not found")
    except NotIncomeCategoryError:
        raise HTTPException(status_code=400, detail="Category is not an income category")

    return income


@router.delete("/{income_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_income(income_id: int, current_user: CurrentUser, db: Annotated[Session, Depends(get_db)]):
    response = delete_income(db, current_user.id, income_id)
    if not response:
        raise HTTPException(status_code=404, detail="Income not found")
