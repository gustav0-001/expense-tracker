import pytest

from tests.helpers import api_create_expense


# 1
def test_stats_require_auth(client):
    response = client.get("/stats/monthly", params={"year": 2026, "month": 12})
    assert response.status_code == 401


# 2
def test_monthly_stats_empty_month(client, auth_headers):
    response = client.get("/stats/monthly", params={"year": 2026, "month": 12}, headers=auth_headers)
    assert response.status_code == 200

    body = response.json()

    assert body == {"year": 2026, "month": 12, "total": "0.00", "count": 0}


# 3
def test_monthly_stats_total_and_boundaries(client, auth_headers, category):
    # out stats
    api_create_expense(client, auth_headers, category['id'], amount="1000.00", spent_at="2026-11-30")
    api_create_expense(client, auth_headers, category['id'], amount="2000.00", spent_at="2027-01-01")
    # in stats
    api_create_expense(client, auth_headers, category['id'], amount="100.50", spent_at="2026-12-01")
    api_create_expense(client, auth_headers, category['id'], amount="50.00", spent_at="2026-12-31")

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

    api_create_expense(client, auth_headers, category['id'], spent_at="2026-12-10")  # expense user1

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
@pytest.mark.parametrize("params", [
    {"year": 2026, "month": 0},
    {"year": 2026, "month": 13},
    {"year": 1999, "month": 12},
    {"year": 2026},
    {"month": 12},
])
def test_monthly_stats_invalid_params(client, auth_headers, params):
    response = client.get("/stats/monthly", params=params, headers=auth_headers)
    assert response.status_code == 422
