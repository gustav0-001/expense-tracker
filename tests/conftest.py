import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401
from app.config import settings
from app.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = make_url(settings.database_url).set(database="expense_tracker_test")

test_engine = create_engine(TEST_DATABASE_URL)

TestingSessionLocal = sessionmaker(bind=test_engine, expire_on_commit=False)


@pytest.fixture(scope="session", autouse=True)
def prepare_database():
    assert test_engine.url.database.endswith("_test")

    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def db():
    session = TestingSessionLocal()
    yield session

    session.rollback()

    for table in reversed(Base.metadata.sorted_tables):
        session.execute(table.delete())
    session.commit()
    session.close()


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def make_auth_headers(client, login):
    client.post("/auth/register", json={"login": login, "password": "12345678"})
    response = client.post("/auth/login", data={"username": login, "password": "12345678"})
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_headers(client):
    return make_auth_headers(client, "ivan")


@pytest.fixture
def other_auth_headers(client):
    return make_auth_headers(client, "anna")


@pytest.fixture
def category(client, auth_headers):
    return client.post("/categories", json={"name": "Food"}, headers=auth_headers).json()


@pytest.fixture
def income_category(client, auth_headers):
    return client.post("/categories", json={"name": "Salary", "is_income": True}, headers=auth_headers).json()
