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


#   -----  API  -----


def test_register_success(client):
    response = client.post("/auth/register", json={"login": "Ivan", "password": "12345678"})

    assert response.status_code == 201
    body = response.json()
    assert body["login"] == "ivan"
    assert body["id"] is not None
    assert "password" not in body
    assert "hashed_password" not in body


def test_register_duplicate_login(client):
    client.post("/auth/register", json={"login": "ivan", "password": "12345678"})
    response = client.post("/auth/register", json={"login": "ivan", "password": "12345678"})
    assert response.status_code == 409


def test_register_duplicate_login_other_case(client):
    client.post("/auth/register", json={"login": "ivan", "password": "12345678"})
    response = client.post("/auth/register", json={"login": "IVAN", "password": "12345678"})
    assert response.status_code == 409


@pytest.mark.parametrize("login, password", [
    ("ab", "12345678"),
    ("iv an", "12345678"),
    ("ivan", "1234567")
])
def test_register_invalid_data(client, login, password):
    response = client.post("/auth/register", json={"login": login, "password": password})
    assert response.status_code == 422

def test_login_success(client):
    client.post("/auth/register", json={"login": "ivan", "password": "12345678"})
    response = client.post("/auth/login", data={"username": "ivan", "password": "12345678"})
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_wrong_password(client):
    client.post("/auth/register", json={"login": "ivan", "password": "12345678"})
    response = client.post("/auth/login", data={"username": "ivan", "password": "wrong-password"})
    assert response.status_code == 401


def test_login_unknown_user(client):
    response = client.post("/auth/login", data={"username": "ivan", "password": "12345678"})
    assert response.status_code == 401


def test_me_without_token(client):
    response = client.get("/auth/me")
    assert response.status_code == 401


def test_me_with_token(client, auth_headers):
    response = client.get("/auth/me", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["login"] == "ivan"
    assert "password" not in body
    assert "hashed_password" not in body



def test_me_with_invalid_token(client):
    response = client.get("/auth/me", headers={"Authorization": "Bearer abc"})
    assert response.status_code == 401