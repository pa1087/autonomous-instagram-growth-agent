import pytest
from fastapi.testclient import TestClient

from app import store
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "test-secret")
    monkeypatch.setenv("AI_PROVIDER", "baseline")
    monkeypatch.setenv("PUBLISHING_ENABLED", "false")
    monkeypatch.setenv("SCHEDULER_ENABLED", "false")
    monkeypatch.setenv("TIMEZONE", "UTC")
    monkeypatch.setattr(store, "DB_PATH", tmp_path / "test-growth.db")
    with TestClient(app) as test_client:
        yield test_client


def sample_payload():
    return {
        "topic": "building consistent habits",
        "media_url": "https://images.unsplash.com/photo-1499750310107-5fef28a66643",
        "format": "IMAGE",
    }


def test_health_and_dashboard_start_in_dry_run(client):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "publishing_enabled": False}

    dashboard = client.get("/api/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json()["publishing_enabled"] is False
    assert dashboard.json()["posts"] == []


def test_generate_endpoint_requires_admin_key(client):
    response = client.post("/api/agents/run", json=sample_payload())
    assert response.status_code == 401


def test_baseline_agent_creates_and_persists_draft(client):
    response = client.post(
        "/api/agents/run",
        json=sample_payload(),
        headers={"X-Admin-Key": "test-secret"},
    )
    assert response.status_code == 200
    post = response.json()
    assert post["id"] > 0
    assert post["status"] == "draft"
    assert post["topic"] == "building consistent habits"
    assert "What most people overlook" in post["caption"]
    assert post["agent_trace"]

    dashboard = client.get("/api/dashboard").json()
    assert dashboard["counts"]["draft"] == 1
    assert dashboard["posts"][0]["id"] == post["id"]


def test_form_fallback_creates_draft_and_redirects(client):
    payload = sample_payload()
    response = client.post(
        "/api/agents/run-form",
        data={**payload, "admin_key": "test-secret"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/"
    posts = client.get("/api/posts").json()
    assert len(posts) == 1
    assert posts[0]["status"] == "draft"


def test_scheduling_is_blocked_while_publishing_is_disabled(client):
    response = client.post(
        "/api/agents/run",
        json=sample_payload(),
        headers={"X-Admin-Key": "test-secret"},
    )
    post_id = response.json()["id"]
    schedule = client.post(
        f"/api/posts/{post_id}/schedule",
        json={"scheduled_at": "2099-01-01T12:00:00Z"},
        headers={"X-Admin-Key": "test-secret"},
    )
    assert schedule.status_code == 403
    assert store.get_post(post_id)["status"] == "draft"


def test_invalid_topic_is_rejected(client):
    payload = sample_payload()
    payload["topic"] = "x"
    response = client.post(
        "/api/agents/run",
        json=payload,
        headers={"X-Admin-Key": "test-secret"},
    )
    assert response.status_code == 422


def test_scheduler_leaves_due_posts_untouched_in_dry_run(client):
    from app.scheduler import process_due_posts

    response = client.post(
        "/api/agents/run",
        json=sample_payload(),
        headers={"X-Admin-Key": "test-secret"},
    )
    post_id = response.json()["id"]
    assert store.schedule_post(post_id, "2000-01-01T00:00:00+00:00")

    process_due_posts()

    assert store.get_post(post_id)["status"] == "scheduled"


def test_manual_publish_is_blocked_in_dry_run(client):
    response = client.post(
        "/api/agents/run",
        json=sample_payload(),
        headers={"X-Admin-Key": "test-secret"},
    )
    post_id = response.json()["id"]

    publish = client.post(
        f"/api/posts/{post_id}/publish-now",
        headers={"X-Admin-Key": "test-secret"},
    )

    assert publish.status_code == 403
    assert store.get_post(post_id)["status"] == "draft"


def test_dashboard_form_has_native_post_fallback(client):
    html = client.get("/").text
    assert 'method="post" action="/api/agents/run-form"' in html
    assert "if (window.submitDraft)" in html
