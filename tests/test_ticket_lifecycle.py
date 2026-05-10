import pytest


@pytest.mark.parametrize(
    ("from_status_endpoint", "to_status"),
    [
        ("status", {"status": "IN_PROGRESS"}),
        ("status", {"status": "RESOLVED"}),
    ],
)
def test_allowed_open_transitions(client, created_ticket, from_status_endpoint, to_status):
    response = client.post(
        f"/tickets/{created_ticket['id']}/{from_status_endpoint}", json=to_status
    )
    assert response.status_code == 200


def test_resolve_and_close_flow(client, created_ticket):
    resolve = client.post(f"/tickets/{created_ticket['id']}/resolve", json={})
    assert resolve.status_code == 200
    close = client.post(f"/tickets/{created_ticket['id']}/close", json={})
    assert close.status_code == 200
    assert close.json()["status"] == "CLOSED"


def test_reopen_from_resolved(client, created_ticket):
    client.post(f"/tickets/{created_ticket['id']}/resolve", json={})
    reopen = client.post(f"/tickets/{created_ticket['id']}/reopen", json={})
    assert reopen.status_code == 200
    assert reopen.json()["status"] == "REOPENED"


def test_reopen_from_closed(client, created_ticket):
    client.post(f"/tickets/{created_ticket['id']}/resolve", json={})
    client.post(f"/tickets/{created_ticket['id']}/close", json={})
    reopen = client.post(f"/tickets/{created_ticket['id']}/reopen", json={})
    assert reopen.status_code == 200


def test_invalid_transition_open_to_closed(client, created_ticket):
    response = client.post(f"/tickets/{created_ticket['id']}/status", json={"status": "CLOSED"})
    assert response.status_code == 409


def test_invalid_close_when_not_resolved(client, created_ticket):
    response = client.post(f"/tickets/{created_ticket['id']}/close", json={})
    assert response.status_code == 409


def test_timeline_records_events(client, created_ticket):
    client.post(f"/tickets/{created_ticket['id']}/status", json={"status": "IN_PROGRESS"})
    client.post(f"/tickets/{created_ticket['id']}/resolve", json={})
    timeline = client.get(f"/tickets/{created_ticket['id']}/timeline")
    assert timeline.status_code == 200
    rows = timeline.json()
    assert len(rows) >= 3
    assert rows[0]["event_type"] == "CREATED"


def test_reopen_edge_case_recomputes_fields(client, created_ticket):
    client.post(f"/tickets/{created_ticket['id']}/resolve", json={})
    reopened = client.post(f"/tickets/{created_ticket['id']}/reopen", json={})
    assert reopened.status_code == 200
    body = reopened.json()
    assert body["resolved_at"] is None
    assert body["closed_at"] is None
