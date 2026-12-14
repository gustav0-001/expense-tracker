from sqlalchemy.orm import Session

from app.models.user import User
from app.security import decode_access_token, verify_password
from app.services.user import get_user_by_id, get_user_by_login


def authenticate_user(db: Session, login: str, password: str) -> User | None:
    user = get_user_by_login(db, login.lower())
    if not user:
        return None

    if not verify_password(password, user.hashed_password):
        return None
    return user


def get_user_by_token(db: Session, token: str) -> User | None:
    user_id = decode_access_token(token)
    if user_id is None:
        return None
    return get_user_by_id(db, user_id)
