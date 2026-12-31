def api_create_expense(client, headers, category_id, amount="100.50", spent_at="2026-12-08", description=None):
    payload = {"category_id": category_id, "amount": amount, "spent_at": spent_at, "description": description}
    response = client.post("/expenses", json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def api_create_income(client, headers, category_id, amount="100.50", received_at="2026-12-08", description=None):
    payload = {
        "category_id": category_id,
        "amount": amount,
        "received_at": received_at,
        "description": description,
    }
    response = client.post("/incomes", json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()
