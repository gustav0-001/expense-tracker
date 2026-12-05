import pytest

from app.security import create_access_token
from app.services.auth import authenticate_user, get_user_by_token
from app.services.user import UserAlreadyExistsError, create_user


def test_create_user_hashes_password(db):
    user = create_user(db, 'ivan', '12345678')

    assert user.id is not None
    assert user.login == 'ivan'
    assert user.hashed_password != '12345678'


def test_create_user_duplicate_login(db):
    user = create_user(db, 'ivan', '12345678')

    with pytest.raises(UserAlreadyExistsError):
        create_user(db, 'ivan', '12345678')


def test_authenticate_user_success(db):
    user = create_user(db, 'ivan', '12345678')

    result = authenticate_user(db, 'ivan', '12345678')

    assert result is not None
    assert result.login == 'ivan'


def test_authenticate_user_wrong_password(db):
    user = create_user(db, 'ivan', '12345678')

    result = authenticate_user(db, 'ivan', 'wrong-password')
    assert result is None


def test_authenticate_user_unknown_login(db):
    result = authenticate_user(db, "nobody", "12345678")
    assert result is None


def test_authenticate_user_login_is_case_insensitive(db):
    user = create_user(db, 'ivan', '12345678')

    result = authenticate_user(db, 'IVAN', '12345678')
    assert result is not None


def test_get_user_by_token(db):
    user = create_user(db, 'ivan', '12345678')
    token = create_access_token(user.id)

    found = get_user_by_token(db, token)
    assert found is not None
    assert found.id == user.id

    assert get_user_by_token(db, token + "x") is None
