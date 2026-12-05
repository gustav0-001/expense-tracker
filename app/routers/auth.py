from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser
from app.schemas.auth import Token
from app.schemas.user import UserCreate, UserRead
from app.security import create_access_token
from app.services.auth import authenticate_user
from app.services.user import UserAlreadyExistsError, create_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: Annotated[Session, Depends(get_db)]):
    try:
        return create_user(db, data.login, data.password)
    except UserAlreadyExistsError:
        raise HTTPException(status_code=409, detail="Login already taken")


@router.post("/login", response_model=Token)
def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: Annotated[Session, Depends(get_db)]):
    user = authenticate_user(db, form_data.username, form_data.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Incorrect login or password",
                            headers={"WWW-Authenticate": "Bearer"})
    return Token(access_token=create_access_token(user.id), token_type="bearer")


@router.get("/me", response_model=UserRead)
def read_me(current_user: CurrentUser):
    return current_user

