import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("FOLIO_DB", str(tmp_path / "folio.db"))
    from app.main import create_app

    with TestClient(create_app()) as test_client:
        yield test_client


def save_article(client, **overrides):
    payload = {
        "url": "https://example.com/article",
        "title": "A saved article",
        "summary": "A short summary of the piece.",
        "tags": ["Essays"],
    }
    payload.update(overrides)
    response = client.post("/api/articles", json=payload)
    assert response.status_code == 201, response.text
    return response.json()
