import pytest

from tests.helpers import api_create_income


@pytest.fixture
def category(income_category):
    return income_category


def create_dated_incomes(client, headers, category_id):
    for day in ("2026-12-01", "2026-12-20", "2026-12-10"):
        api_create_income(client, headers, category_id, received_at=day)


# 1
def test_incomes_require_auth(client):
    assert client.get("/incomes").status_code == 401
    assert (
        client.post("/incomes", json={"category_id": 1, "amount": "10.00", "received_at": "2026-12-08"}).status_code
        == 401
    )


# 2
def test_create_income(client, auth_headers, category):
    payload = {"category_id": category["id"], "amount": "100.50", "received_at": "2026-12-08", "description": "Coffee"}

    response = client.post("/incomes", json=payload, headers=auth_headers)

    assert response.status_code == 201
    body = response.json()
    assert "id" in body
    assert body["amount"] == "100.50"
    assert body["category_id"] == category["id"]
    assert body["received_at"] == "2026-12-08"
    assert body["description"] == "Coffee"
    assert "user_id" not in body


# 3
def test_create_income_without_description(client, auth_headers, category):
    payload = {
        "category_id": category["id"],
        "amount": "100.50",
        "received_at": "2026-12-08",
    }

    response = client.post("/incomes", json=payload, headers=auth_headers)
    assert response.status_code == 201

    body = response.json()

    assert body["description"] is None


# 4
@pytest.mark.parametrize(
    "field, value",
    [
        ("amount", "0"),
        ("amount", "-5"),
        ("amount", "100.555"),
        ("received_at", "2026-13-45"),
        ("category_id", 0),
    ],
)
def test_create_income_invalid_data(client, auth_headers, category, field, value):
    payload = {"category_id": category["id"], "amount": "100.50", "received_at": "2026-12-08"}
    payload[field] = value

    response = client.post("/incomes", json=payload, headers=auth_headers)
    assert response.status_code == 422


# 5
def test_create_income_unknown_category(client, auth_headers):
    payload = {"category_id": 99999, "amount": "100.50", "received_at": "2026-12-08"}
    response = client.post("/incomes", json=payload, headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"


# 6
def test_create_income_other_users_category(client, other_auth_headers, category):
    payload = {"category_id": category["id"], "amount": "100.50", "received_at": "2026-12-08"}
    response = client.post("/incomes", json=payload, headers=other_auth_headers)

    assert response.status_code == 404
    assert client.get("/incomes", headers=other_auth_headers).json() == []


# 7
def test_list_incomes(client, auth_headers, category):
    create_dated_incomes(client, auth_headers, category["id"])

    response = client.get("/incomes", headers=auth_headers)

    assert response.status_code == 200
    dates = [e["received_at"] for e in response.json()]
    assert dates == ["2026-12-20", "2026-12-10", "2026-12-01"]


# 8
def test_list_incomes_filter_by_dates(client, auth_headers, category):
    create_dated_incomes(client, auth_headers, category["id"])

    response = client.get("/incomes", params={"date_from": "2026-12-05", "date_to": "2026-12-15"}, headers=auth_headers)

    assert response.status_code == 200
    dates = [e["received_at"] for e in response.json()]
    assert dates == ["2026-12-10"]

    response = client.get("/incomes", params={"date_from": "2026-12-10", "date_to": "2026-12-10"}, headers=auth_headers)

    assert response.status_code == 200
    assert [e["received_at"] for e in response.json()] == ["2026-12-10"]


# 9
def test_list_incomes_filter_by_category(client, auth_headers, category):
    taxi = client.post("/categories", json={"name": "Bonus", "is_income": True}, headers=auth_headers).json()
    api_create_income(client, auth_headers, category["id"])
    api_create_income(client, auth_headers, category["id"])
    api_create_income(client, auth_headers, taxi["id"])

    response = client.get("/incomes", params={"category_id": taxi["id"]}, headers=auth_headers)

    assert response.status_code == 200

    body = response.json()

    assert len(body) == 1
    assert body[0]["category_id"] == taxi["id"]


# 10
def test_list_incomes_invalid_date_range(client, auth_headers):
    response = client.get("/incomes", params={"date_from": "2026-12-20", "date_to": "2026-12-01"}, headers=auth_headers)
    assert response.status_code == 422


# 11
def test_list_incomes_pagination(client, auth_headers, category):
    for day in range(1, 6):
        api_create_income(client, auth_headers, category["id"], received_at=f"2026-12-{day:02d}")

    response = client.get("/incomes", params={"limit": 2}, headers=auth_headers)
    assert response.status_code == 200
    assert [e["received_at"] for e in response.json()] == ["2026-12-05", "2026-12-04"]

    response = client.get("/incomes", params={"limit": 2, "offset": 2}, headers=auth_headers)
    assert response.status_code == 200
    assert [e["received_at"] for e in response.json()] == ["2026-12-03", "2026-12-02"]

    response = client.get("/incomes", params={"limit": 2, "offset": 4}, headers=auth_headers)
    assert response.status_code == 200
    assert [e["received_at"] for e in response.json()] == ["2026-12-01"]

    response = client.get("/incomes", params={"offset": 10}, headers=auth_headers)
    assert response.status_code == 200
    assert [e["received_at"] for e in response.json()] == []


# 12
@pytest.mark.parametrize("param, value", [("limit", 0), ("limit", 101), ("offset", -1)])
def test_list_incomes_invalid_pagination(client, auth_headers, param, value):
    response = client.get("/incomes", params={param: value}, headers=auth_headers)
    assert response.status_code == 422


# 13
def test_get_income(client, auth_headers, category):
    income = api_create_income(client, auth_headers, category["id"])

    response = client.get(f"/incomes/{income['id']}", headers=auth_headers)

    assert response.status_code == 200
    body = response.json()

    assert body["id"] == income["id"]
    assert body["amount"] == "100.50"

    response = client.get("/incomes/99999", headers=auth_headers)

    assert response.status_code == 404


# 14
def test_update_income(client, auth_headers, category):
    income = api_create_income(client, auth_headers, category["id"])
    url = f"/incomes/{income['id']}"
    payload = {"category_id": category["id"], "amount": "250.00", "received_at": "2026-12-09", "description": "Taxi"}

    response = client.put(url, json=payload, headers=auth_headers)
    assert response.status_code == 200

    body = response.json()

    assert body["amount"] == "250.00"
    assert body["received_at"] == "2026-12-09"
    assert body["description"] == "Taxi"

    response = client.get(url, headers=auth_headers)

    assert response.status_code == 200
    body = response.json()

    assert body["amount"] == "250.00"
    assert body["received_at"] == "2026-12-09"
    assert body["description"] == "Taxi"


# 15 have questions
def test_update_income_unknown_category(client, auth_headers, category):
    income = api_create_income(client, auth_headers, category["id"])
    url = f"/incomes/{income['id']}"
    payload = {"category_id": 99999, "amount": "250.00", "received_at": "2026-12-09", "description": "Taxi"}

    response = client.put(url, json=payload, headers=auth_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Category not found"

    response = client.get(url, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["amount"] == "100.50"


# 16
def test_update_income_other_users_category(client, auth_headers, other_auth_headers, category):
    other_category = client.post(
        "/categories", json={"name": "Rent", "is_income": True}, headers=other_auth_headers
    ).json()
    income = api_create_income(client, auth_headers, category["id"])
    url = f"/incomes/{income['id']}"
    payload = {
        "category_id": other_category["id"],
        "amount": "250.00",
        "received_at": "2026-12-09",
        "description": "Taxi",
    }

    response = client.put(url, json=payload, headers=auth_headers)
    assert response.status_code == 404

    response = client.get(url, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["category_id"] == category["id"]


# 17
def test_delete_income(client, auth_headers, category):
    income = api_create_income(client, auth_headers, category["id"])
    url = f"/incomes/{income['id']}"

    response = client.delete(url, headers=auth_headers)
    assert response.status_code == 204

    response = client.get(url, headers=auth_headers)
    assert response.status_code == 404

    response = client.delete(url, headers=auth_headers)
    assert response.status_code == 404


# 18
def test_incomes_isolation_between_users(client, auth_headers, other_auth_headers, category):
    income = api_create_income(client, auth_headers, category["id"])
    url = f"/incomes/{income['id']}"
    payload = {"category_id": category["id"], "amount": "250.00", "received_at": "2026-12-09", "description": "Taxi"}

    response = client.get("/incomes", headers=other_auth_headers)
    assert response.status_code == 200
    assert response.json() == []

    assert client.get(url, headers=other_auth_headers).status_code == 404
    assert client.put(url, json=payload, headers=other_auth_headers).status_code == 404
    assert client.delete(url, headers=other_auth_headers).status_code == 404

    response = client.get(url, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["amount"] == "100.50"


# 19
def test_create_income_in_expense_category(client, auth_headers):
    expense_category = client.post("/categories", json={"name": "Food"}, headers=auth_headers).json()
    response = client.post(
        "/incomes",
        json={"category_id": expense_category["id"], "amount": "100.00", "received_at": "2026-12-09"},
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Category is not an income category"


# 20
def test_update_income_to_expense_category(client, auth_headers, category):
    income = api_create_income(client, headers=auth_headers, category_id=category["id"])
    expense_category = client.post("/categories", json={"name": "Food"}, headers=auth_headers).json()

    update_income = client.put(
        f"/incomes/{income['id']}",
        json={
            "category_id": expense_category["id"],
            "amount": "250.00",
            "received_at": "2026-12-09",
            "description": None,
        },
        headers=auth_headers,
    )

    assert update_income.status_code == 400

    response = client.get(f"/incomes/{income['id']}", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["category_id"] == income["category_id"]
