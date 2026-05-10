from datetime import UTC, datetime, timedelta


def test_create_ticket(client, created_client, created_user):
    response = client.post(
        "/tickets",
        json={
            "client_id": created_client["id"],
            "title": "Latency spike",
            "description": "P95 doubled",
            "category": "INCIDENT",
            "priority": "P1",
            "assignee_id": created_user["id"],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["ticket_number"].startswith("TIC-")
    assert body["priority"] == "P1"


def test_list_tickets_with_filters(client, created_ticket, created_client):
    response = client.get(f"/tickets?client_id={created_client['id']}&priority=P2")
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 1
    assert rows[0]["id"] == created_ticket["id"]


def test_get_ticket_by_id(client, created_ticket):
    response = client.get(f"/tickets/{created_ticket['id']}")
    assert response.status_code == 200
    assert response.json()["id"] == created_ticket["id"]


def test_patch_ticket_priority(client, created_ticket):
    response = client.patch(
        f"/tickets/{created_ticket['id']}",
        json={"priority": "P1", "category": "BUG", "title": "Updated title"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["priority"] == "P1"
    assert body["category"] == "BUG"
    assert body["title"] == "Updated title"


def test_ticket_date_filter(client, created_client, created_user):
    old_date = (datetime.now(UTC) - timedelta(days=30)).isoformat()
    client.post(
        "/tickets",
        json={
            "client_id": created_client["id"],
            "title": "Legacy issue",
            "description": "older",
            "priority": "P3",
            "category": "BUG",
            "assignee_id": created_user["id"],
            "opened_at": old_date,
        },
    )
    since = (datetime.now(UTC) - timedelta(days=7)).isoformat()
    response = client.get("/tickets", params={"date_from": since})
    assert response.status_code == 200
    assert len(response.json()) == 0


def test_ticket_pagination(client, created_client, created_user):
    for i in range(4):
        client.post(
            "/tickets",
            json={
                "client_id": created_client["id"],
                "title": f"Issue {i}",
                "description": "desc",
                "category": "INCIDENT",
                "priority": "P3",
                "assignee_id": created_user["id"],
            },
        )
    response = client.get("/tickets?page=1&page_size=2")
    assert response.status_code == 200
    assert len(response.json()) == 2
