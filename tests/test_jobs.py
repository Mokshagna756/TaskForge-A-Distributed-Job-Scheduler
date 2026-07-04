from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_projects():
    response = client.get("/projects")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_queues():
    response = client.get("/queues")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_jobs():
    response = client.get("/jobs")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_dashboard_stats():
    response = client.get("/dashboard/stats")

    assert response.status_code == 200

    data = response.json()

    assert "jobs" in data
    assert "total_workers" in data
    assert "total_queues" in data


def test_invalid_job():
    response = client.get("/jobs/99999")

    assert response.status_code == 404