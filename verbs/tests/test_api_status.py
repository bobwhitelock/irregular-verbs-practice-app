import pytest


@pytest.mark.django_db
def test_status_reports_stub_mode(client, stub_model):
    response = client.get("/api/status")
    assert response.status_code == 200
    assert response.json() == {"stub_mode": True}
