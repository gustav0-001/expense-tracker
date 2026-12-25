from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.models.expense import Expense
from app.services.category import (
    CategoryAlreadyExistsError,
    CategoryHasExpensesError,
    create_category,
    delete_category,
    get_categories,
    get_category,
    update_category,
)
from app.services.user import create_user
from tests.helpers import api_create_income


def make_user(db, login="ivan"):
    return create_user(db, login, "12345678")


def test_create_category(db):
    user = make_user(db)

    category = create_category(db, user.id, "Food")

    assert category.id is not None
    assert category.name == "Food"
    assert category.user_id == user.id


def test_create_category_duplicate_other_case(db):
    """
    Нельзя создать категорию, название которой уже используется. Даже с другим регистром
    """
    user = make_user(db)

    create_category(db, user.id, "Food")

    with pytest.raises(CategoryAlreadyExistsError):
        create_category(db, user.id, "food")


def test_same_name_for_different_user(db):
    us1 = make_user(db, "ivan")
    us2 = make_user(db, "anna")

    cat1 = create_category(db, us1.id, "Food")
    cat2 = create_category(db, us2.id, "Food")
    assert cat1.id != cat2.id


def test_get_categories_returns_only_own(db):
    us1 = make_user(db, "ivan")
    us2 = make_user(db, "anna")

    create_category(db, us1.id, "Food")
    create_category(db, us1.id, "Taxi")

    create_category(db, us2.id, "Rent")

    assert [x.name for x in get_categories(db, us1.id)] == ["Food", "Taxi"]


def test_get_category_of_other_user_is_none(db):
    us1 = make_user(db, "ivan")
    us2 = make_user(db, "anna")

    category = create_category(db, us1.id, "Food")

    assert get_category(db, us1.id, category.id) is not None
    result = get_category(db, us2.id, category.id)
    assert result is None


def test_update_category_renames(db):
    user = make_user(db)
    category = create_category(db, user.id, "Food")
    updated = update_category(db, user.id, category.id, "Groceries")

    assert updated is not None
    assert updated.name == "Groceries"

    missing = update_category(db, user.id, 99999, "X")
    assert missing is None


def test_update_category_to_existing_name_raises(db):
    """
    Нельзя переименовать категорию, если новое название уже занято, даже если буквы другого регистра
    """
    user = make_user(db)
    create_category(db, user.id, "Food")
    taxi = create_category(db, user.id, "Taxi")

    with pytest.raises(CategoryAlreadyExistsError):
        update_category(db, user.id, taxi.id, "food")


def test_update_category_to_change_case_of_own_name(db):
    """
    Категорию можно переименовать используя то же название, но с другим регистром
    """
    user = make_user(db)
    category = create_category(db, user.id, "food")
    updated = update_category(db, user.id, category.id, "Food")

    assert updated is not None
    assert updated.name == "Food"


def test_delete_category(db):
    user = make_user(db)
    category = create_category(db, user.id, "Food")
    category_id = category.id

    assert delete_category(db, user.id, category.id) is True
    assert get_category(db, user.id, category_id) is None
    assert delete_category(db, user.id, category_id) is False


def add_expense(db, user, category):
    """Помощник, расходов пока нет"""
    expense = Expense(user_id=user.id, category_id=category.id, amount=Decimal("100.50"), spent_at=date(2026, 12, 8))
    db.add(expense)
    db.commit()
    return expense


def test_delete_category_with_expenses_raises(db):
    user = make_user(db)
    category = create_category(db, user.id, "Food")
    add_expense(db, user, category)

    with pytest.raises(CategoryHasExpensesError) as exc_info:
        delete_category(db, user.id, category.id)

    assert exc_info.value.expenses_count == 1
    assert get_category(db, user.id, category.id) is not None


def test_delete_category_with_expenses_force(db):
    user = make_user(db)
    category = create_category(db, user.id, "Food")
    add_expense(db, user, category)

    assert delete_category(db, user.id, category.id, force=True) is True
    assert db.scalar(select(func.count()).select_from(Expense)) == 0


# --- API ---
def api_create_category(client, headers, name="Food"):
    return client.post("/categories", json={"name": name}, headers=headers).json()


def test_categories_require_auth(client):
    assert client.get("/categories").status_code == 401
    assert client.post("/categories", json={"name": "Food"}).status_code == 401


def test_create_category_api(client, auth_headers):
    response = client.post("/categories", json={"name": "Food"}, headers=auth_headers)

    assert response.status_code == 201
    body = response.json()

    assert body["name"] == "Food"
    assert "id" in body
    assert "user_id" not in body


def test_create_category_duplicate_api(client, auth_headers):
    api_create_category(client, auth_headers, "Food")
    response = client.post("/categories", json={"name": "food"}, headers=auth_headers)

    assert response.status_code == 409


def test_create_category_empty_name_api(client, auth_headers):
    response = client.post("/categories", json={"name": "   "}, headers=auth_headers)

    assert response.status_code == 422


def test_list_categories_api(client, auth_headers):
    api_create_category(client, auth_headers, "Taxi")
    api_create_category(client, auth_headers, "Food")

    response = client.get("/categories", headers=auth_headers)

    assert response.status_code == 200
    assert [x["name"] for x in response.json()] == ["Food", "Taxi"]


def test_get_category_api(db, client, auth_headers):
    category = api_create_category(client, auth_headers, "Food")
    response = client.get(f"/categories/{category['id']}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["name"] == "Food"

    response_2 = client.get(f"/categories/{99999}", headers=auth_headers)

    assert response_2.status_code == 404


def test_rename_category_api(client, auth_headers):
    category = api_create_category(client, auth_headers, "Food")

    response = client.put(f"/categories/{category['id']}", json={"name": "Groceries"}, headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["name"] == "Groceries"


def test_rename_category_conflict_api(client, auth_headers):
    api_create_category(client, auth_headers, "Food")
    taxi = api_create_category(client, auth_headers, "Taxi")

    response = client.put(f"/categories/{taxi['id']}", json={"name": "food"}, headers=auth_headers)

    assert response.status_code == 409


def test_delete_category_api(client, auth_headers):
    category = api_create_category(client, auth_headers, "Food")
    url = f"/categories/{category['id']}"

    response = client.delete(url, headers=auth_headers)

    assert response.status_code == 204
    assert client.get(url, headers=auth_headers).status_code == 404


def test_category_isolation_between_users(client, auth_headers, other_auth_headers):
    category = api_create_category(client, auth_headers, "Food")
    url = f"/categories/{category['id']}"

    response = client.get("/categories", headers=other_auth_headers)
    assert response.status_code == 200
    assert response.json() == []

    assert client.get(url, headers=other_auth_headers).status_code == 404
    assert client.put(url, json={"name": "Hacked"}, headers=other_auth_headers).status_code == 404

    response = client.get(url, headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["name"] == "Food"
    assert client.delete(url, headers=other_auth_headers).status_code == 404


def test_delete_category_with_expenses_needs_force(client, db, auth_headers):
    category = api_create_category(client, auth_headers, "Food")
    url = f"/categories/{category['id']}"
    user_id = client.get("/auth/me", headers=auth_headers).json()["id"]

    db.add(Expense(user_id=user_id, category_id=category["id"], amount=Decimal("100.50"), spent_at=date(2026, 12, 8)))

    response = client.delete(url, headers=auth_headers)
    assert response.status_code == 409
    assert "1" in response.json()["detail"]

    response = client.get(url, headers=auth_headers)

    assert response.status_code == 200

    response = client.delete(url + "?force=true", headers=auth_headers)

    assert response.status_code == 204
    assert db.scalar(select(func.count()).select_from(Expense)) == 0


def test_rename_category_empty_name_api(client, auth_headers):
    category = api_create_category(client, auth_headers, "Food")
    url = f"/categories/{category['id']}"
    response = client.put(url, json={"name": "   "}, headers=auth_headers)

    assert response.status_code == 422


def test_get_category_invalid_id_api(client, auth_headers):
    response = client.get("/categories/abc", headers=auth_headers)

    assert response.status_code == 422


def test_delete_category_not_found_api(client, auth_headers):
    response = client.delete("/categories/99999", headers=auth_headers)
    assert response.status_code == 404


def test_create_income_category_api(client, auth_headers):
    response = client.post("/categories", json={"name": "Salary", "is_income": True}, headers=auth_headers)
    assert response.status_code == 201

    body = response.json()
    assert body["is_income"] is True

    response = client.post("/categories", json={"name": "Food"}, headers=auth_headers)
    assert response.status_code == 201
    body = response.json()
    assert body["is_income"] is False


def test_same_name_in_both_kinds_api(client, auth_headers):
    assert client.post("/categories", json={"name": "Salary"}, headers=auth_headers).status_code == 201
    assert (
        client.post("/categories", json={"name": "Salary", "is_income": True}, headers=auth_headers).status_code == 201
    )
    assert client.post("/categories", json={"name": "salary"}, headers=auth_headers).status_code == 409
    assert (
        client.post("/categories", json={"name": "salary", "is_income": True}, headers=auth_headers).status_code == 409
    )


def test_delete_income_category_with_incomes_needs_force(client, auth_headers, income_category):
    api_create_income(client, auth_headers, income_category["id"])
    url = f"/categories/{income_category['id']}"

    response = client.delete(url, headers=auth_headers)
    assert response.status_code == 409

    response = client.get(url, headers=auth_headers)
    assert response.status_code == 200

    response = client.delete(
        url + "?force=true", headers=auth_headers
    )  # ?force=true - удаление категории вместе с записями, защита от удаления категории если в ней есть записи
    assert response.status_code == 204

    response = client.get("/incomes", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == []


def test_category_kind_cannot_be_changed(client, auth_headers):
    category_id = client.post("/categories", json={"name": "Food"}, headers=auth_headers).json()
    response = client.put(
        f"/categories/{category_id['id']}", json={"name": "Groceries", "is_income": True}, headers=auth_headers
    )
    assert response.status_code == 200

    body = response.json()
    assert body["name"] == "Groceries"
    assert body["is_income"] is False
