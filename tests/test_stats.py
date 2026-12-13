import pytest

from tests.helpers import api_create_expense


#1
def test_stats_require_auth(client):
    response = client.get("/stats/monthly", params={"year": 2026, "month": 12})
    assert response.status_code == 401


#2
def test_monthly_stats_empty_month(client, auth_headers):
    response = client.get("/stats/monthly", params={"year": 2026, "month": 12}, headers=auth_headers)
    assert response.status_code == 200

    body = response.json()

    assert body == {"year": 2026, "month": 12, "total": "0.00", "count": 0}