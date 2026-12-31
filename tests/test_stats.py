import pytest

from tests.helpers import api_create_expense, api_create_income


# 1
def test_stats_require_auth(client):
    response = client.get("/stats/monthly", params={"year": 2026, "month": 12})
    assert response.status_code == 401


# 2
def test_monthly_stats_empty_month(client, auth_headers):
    response = client.get("/stats/monthly", params={"year": 2026, "month": 12}, headers=auth_headers)
    assert response.status_code == 200

    body = response.json()

    assert body == {
        "year": 2026,
        "month": 12,
        "total": "0.00",
        "count": 0,
        "by_category": [],
        "income_total": "0.00",
        "income_count": 0,
        "balance": "0.00",
        "income_by_category": [],
    }


# 3
def test_monthly_stats_total_and_boundaries(client, auth_headers, category):
    # out stats
    api_create_expense(client, auth_headers, category["id"], amount="1000.00", spent_at="2026-11-30")
    api_create_expense(client, auth_headers, category["id"], amount="2000.00", spent_at="2027-01-01")
    # in stats
    api_create_expense(client, auth_headers, category["id"], amount="100.50", spent_at="2026-12-01")
    api_create_expense(client, auth_headers, category["id"], amount="50.00", spent_at="2026-12-31")

    response = client.get("/stats/monthly", params={"year": 2026, "month": 12}, headers=auth_headers)
    assert response.status_code == 200

    body = response.json()

    assert body["total"] == "150.50"
    assert body["count"] == 2


# 4
def test_monthly_stats_only_own_expenses(client, auth_headers, other_auth_headers, category):
    """
    Чужие расходы не попадают в статистику
    """

    api_create_expense(client, auth_headers, category["id"], spent_at="2026-12-10")  # expense user1

    response = client.get("/stats/monthly", params={"year": 2026, "month": 12}, headers=other_auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == "0.00"
    assert body["count"] == 0

    response = client.get("/stats/monthly", params={"year": 2026, "month": 12}, headers=auth_headers)
    assert response.status_code == 200

    body = response.json()
    assert body["count"] == 1


# 5
@pytest.mark.parametrize(
    "params",
    [
        {"year": 2026, "month": 0},
        {"year": 2026, "month": 13},
        {"year": 1999, "month": 12},
        {"year": 2026},
        {"month": 12},
    ],
)
def test_monthly_stats_invalid_params(client, auth_headers, params):
    response = client.get("/stats/monthly", params=params, headers=auth_headers)
    assert response.status_code == 422


# 6
def test_monthly_stats_by_category(client, auth_headers, category):
    taxi = client.post("/categories", json={"name": "Taxi"}, headers=auth_headers).json()
    api_create_expense(client, auth_headers, category["id"], amount="100.50", spent_at="2026-12-05")
    api_create_expense(client, auth_headers, category["id"], amount="50.00", spent_at="2026-12-20")
    api_create_expense(client, auth_headers, taxi["id"], amount="200.00", spent_at="2026-12-10")
    api_create_expense(client, auth_headers, category["id"], amount="1000.00", spent_at="2026-11-15")

    response = client.get("/stats/monthly", params={"year": 2026, "month": 12}, headers=auth_headers)
    assert response.status_code == 200

    body = response.json()
    assert body["total"] == "350.50"

    result = [(c["category_name"], c["total"], c["count"]) for c in body["by_category"]]
    assert result == [("Taxi", "200.00", 1), ("Food", "150.50", 2)]


# 7
def test_monthly_stats_by_category_only_own(client, auth_headers, other_auth_headers, category):
    rent = client.post("/categories", json={"name": "Rent"}, headers=other_auth_headers).json()
    api_create_expense(client, auth_headers, category["id"], amount="100.50", spent_at="2026-12-05")
    api_create_expense(client, other_auth_headers, rent["id"], amount="500.00", spent_at="2026-12-20")

    response = client.get("/stats/monthly", params={"year": 2026, "month": 12}, headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    result = [c["category_name"] for c in body["by_category"]]
    assert result == ["Food"]

    response = client.get("/stats/monthly", params={"year": 2026, "month": 12}, headers=other_auth_headers)
    assert response.status_code == 200
    body = response.json()
    result = [c["category_name"] for c in body["by_category"]]
    assert result == ["Rent"]


# 8
def test_monthly_stats_income_and_balance(client, auth_headers, category, income_category):
    api_create_expense(client, auth_headers, category["id"], amount="100.50", spent_at="2026-12-05")
    api_create_expense(client, auth_headers, category["id"], amount="50.00", spent_at="2026-12-20")
    api_create_income(client, auth_headers, income_category["id"], amount="1000.00", received_at="2026-12-01")
    api_create_income(client, auth_headers, income_category["id"], amount="500.00", received_at="2026-11-30")

    response = client.get("/stats/monthly", params={"year": 2026, "month": 12}, headers=auth_headers)
    body = response.json()

    assert body["total"] == "150.50"
    assert body["count"] == 2
    assert body["income_total"] == "1000.00"
    assert body["income_count"] == 1
    assert body["balance"] == "849.50"


# 9
def test_monthly_stats_income_by_category(client, auth_headers, income_category):
    bonus = client.post("/categories", json={"name": "Bonus", "is_income": True}, headers=auth_headers).json()
    api_create_income(client, auth_headers, income_category["id"], amount="1000.00", received_at="2026-12-01")
    api_create_income(client, auth_headers, income_category["id"], amount="200.00", received_at="2026-12-15")
    api_create_income(client, auth_headers, bonus["id"], amount="300.00", received_at="2026-12-10")

    response = client.get("/stats/monthly", params={"year": 2026, "month": 12}, headers=auth_headers)
    assert response.status_code == 200

    body = response.json()
    check_list = [(c["category_name"], c["total"], c["count"]) for c in body["income_by_category"]]

    assert check_list == [("Salary", "1200.00", 2), ("Bonus", "300.00", 1)]
    assert body["by_category"] == []


# 10
def test_monthly_stats_negative_balance(client, auth_headers, category):
    api_create_expense(client, auth_headers, category["id"])

    response = client.get("/stats/monthly", params={"year": 2026, "month": 12}, headers=auth_headers)
    assert response.status_code == 200

    body = response.json()

    assert body["income_total"] == "0.00"
    assert body["balance"] == "-100.50"


# 11
def test_monthly_stats_income_only_own(client, auth_headers, other_auth_headers, income_category):
    api_create_income(client, auth_headers, income_category["id"])

    response = client.get(
        "/stats/monthly", params={"year": 2026, "month": 12}, headers=other_auth_headers
    )  # проверка, что у другого пользователя
    # нет данных первого
    body = response.json()

    assert body["income_total"] == "0.00"
    assert body["income_count"] == 0
    assert body["income_by_category"] == []

    # проверка доходов первого
    response = client.get("/stats/monthly", params={"year": 2026, "month": 12}, headers=auth_headers)
    body = response.json()

    assert body["income_count"] == 1
