from datetime import date, timedelta

from tests.conftest import register_and_login


def _create(client, headers, **overrides):
    payload = {"company": "Zetheta", "role": "Data Analyst"}
    payload.update(overrides)
    response = client.post("/applications", json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_and_get_application(client, auth_headers):
    created = _create(client, auth_headers, location="Remote")
    assert created["company"] == "Zetheta"
    assert created["status"] == "applied"
    assert created["applied_date"] == date.today().isoformat()

    response = client.get(f"/applications/{created['id']}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_applications_require_auth(client):
    assert client.get("/applications").status_code in (401, 403)
    assert client.post(
        "/applications", json={"company": "X", "role": "Y"}
    ).status_code in (401, 403)


def test_invalid_status_rejected(client, auth_headers):
    response = client.post(
        "/applications",
        json={"company": "X", "role": "Y", "status": "ghosted"},
        headers=auth_headers,
    )
    assert response.status_code == 422


def test_missing_company_rejected(client, auth_headers):
    response = client.post(
        "/applications", json={"role": "Data Analyst"}, headers=auth_headers
    )
    assert response.status_code == 422


def test_update_and_delete_application(client, auth_headers):
    created = _create(client, auth_headers)

    response = client.patch(
        f"/applications/{created['id']}",
        json={"status": "interview", "notes": "Round 1 scheduled"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "interview"
    assert response.json()["company"] == "Zetheta"  # untouched fields stay

    response = client.delete(f"/applications/{created['id']}", headers=auth_headers)
    assert response.status_code == 204
    assert (
        client.get(f"/applications/{created['id']}", headers=auth_headers).status_code
        == 404
    )


def test_user_isolation(client, auth_headers):
    created = _create(client, auth_headers)
    other_headers = register_and_login(client, email="someone@example.com")

    # The other user sees an empty list and cannot touch the application.
    assert client.get("/applications", headers=other_headers).json() == []
    assert (
        client.get(f"/applications/{created['id']}", headers=other_headers).status_code
        == 404
    )
    assert (
        client.patch(
            f"/applications/{created['id']}",
            json={"status": "offer"},
            headers=other_headers,
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/applications/{created['id']}", headers=other_headers
        ).status_code
        == 404
    )


def test_filter_by_status_and_company(client, auth_headers):
    _create(client, auth_headers, company="Zetheta", status="interview")
    _create(client, auth_headers, company="Capital Engineering", status="applied")
    _create(client, auth_headers, company="Zeta", status="applied")

    response = client.get("/applications?status=applied", headers=auth_headers)
    assert {a["company"] for a in response.json()} == {"Capital Engineering", "Zeta"}

    response = client.get("/applications?company=zet", headers=auth_headers)
    assert {a["company"] for a in response.json()} == {"Zetheta", "Zeta"}


def test_pagination(client, auth_headers):
    for i in range(5):
        _create(client, auth_headers, company=f"Company {i}")

    page1 = client.get("/applications?limit=2&offset=0", headers=auth_headers).json()
    page2 = client.get("/applications?limit=2&offset=2", headers=auth_headers).json()
    assert len(page1) == 2
    assert len(page2) == 2
    assert {a["id"] for a in page1}.isdisjoint({a["id"] for a in page2})


def test_stats(client, auth_headers):
    _create(client, auth_headers, company="A", status="applied")
    _create(client, auth_headers, company="B", status="interview")
    _create(client, auth_headers, company="C", status="rejected")
    _create(
        client,
        auth_headers,
        company="D",
        status="applied",
        applied_date=(date.today() - timedelta(days=30)).isoformat(),
    )

    response = client.get("/applications/stats", headers=auth_headers)
    assert response.status_code == 200
    stats = response.json()
    assert stats["total"] == 4
    assert stats["by_status"]["applied"] == 2
    assert stats["by_status"]["interview"] == 1
    assert stats["by_status"]["offer"] == 0
    # 2 of 4 got a response (interview + rejected).
    assert stats["response_rate"] == 50.0
    assert stats["applications_this_week"] == 3


def test_stats_empty(client, auth_headers):
    stats = client.get("/applications/stats", headers=auth_headers).json()
    assert stats["total"] == 0
    assert stats["response_rate"] == 0.0


def test_export_csv(client, auth_headers):
    _create(client, auth_headers, company="Zetheta", role="Data Analyst")
    _create(client, auth_headers, company="Acme, Inc.", role="Backend Engineer")

    response = client.get("/applications/export.csv", headers=auth_headers)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    lines = response.text.strip().splitlines()
    assert lines[0].startswith("id,company,role,status")
    assert len(lines) == 3  # header + 2 applications
    assert "Zetheta" in response.text
