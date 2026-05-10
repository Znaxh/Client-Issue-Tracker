from datetime import UTC, datetime, timedelta


def _seed_small_dataset(client, created_client, created_user):
    for i in range(8):
        opened_at = (datetime.now(UTC) - timedelta(days=i * 3)).isoformat()
        ticket = client.post(
            "/tickets",
            json={
                "client_id": created_client["id"],
                "title": f"Analytics ticket {i}",
                "description": "desc",
                "priority": "P2" if i % 2 else "P3",
                "category": "INCIDENT",
                "assignee_id": created_user["id"],
                "opened_at": opened_at,
            },
        ).json()
        client.post(f"/tickets/{ticket['id']}/respond", json={})
        if i % 3 != 0:
            client.post(f"/tickets/{ticket['id']}/resolve", json={})
        client.post(
            f"/tickets/{ticket['id']}/root-causes",
            json={"root_cause_codes": ["CONFIG"]},
        )


def test_kpis_endpoint(client, created_client, created_user):
    _seed_small_dataset(client, created_client, created_user)
    response = client.get("/analytics/kpis")
    assert response.status_code == 200
    body = response.json()
    assert {"total_tickets", "open_tickets", "breach_rate", "mtta_minutes", "mttr_minutes"} <= set(
        body
    )


def test_weekly_volume_endpoint(client, created_client, created_user):
    _seed_small_dataset(client, created_client, created_user)
    response = client.get("/analytics/weekly-volume")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_sla_compliance_endpoint(client, created_client, created_user):
    _seed_small_dataset(client, created_client, created_user)
    response = client.get("/analytics/sla-compliance")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_mtta_mttr_endpoint(client, created_client, created_user):
    _seed_small_dataset(client, created_client, created_user)
    response = client.get("/analytics/mtta-mttr")
    assert response.status_code == 200
    assert "mtta_minutes_avg" in response.json()


def test_breach_breakdown_endpoint(client, created_client, created_user):
    _seed_small_dataset(client, created_client, created_user)
    response = client.get("/analytics/breach-breakdown")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_root_causes_endpoint(client, created_client, created_user):
    _seed_small_dataset(client, created_client, created_user)
    response = client.get("/analytics/root-causes")
    assert response.status_code == 200
    rows = response.json()
    assert rows
    assert "root_cause_code" in rows[0]


def test_aging_endpoint(client, created_client, created_user):
    _seed_small_dataset(client, created_client, created_user)
    response = client.get("/analytics/aging")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_high_risk_endpoint(client, created_client, created_user):
    _seed_small_dataset(client, created_client, created_user)
    response = client.get("/analytics/high-risk-open-tickets")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
