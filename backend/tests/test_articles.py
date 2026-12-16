from tests.conftest import save_article


def test_health(client):
    assert client.get("/api/health").json() == {"ok": True}


def test_create_get_and_normalize_tags(client):
    created = save_article(
        client,
        url="https://example.com/rivers",
        title="  Rivers  ",
        tags=["Machine Learning", "machine-learning", "ML/Ops"],
        summary="   ",
    )
    assert created["title"] == "Rivers"
    assert created["summary"] is None
    assert created["excerpt"] == ""
    assert created["word_count"] == 0
    assert created["tags"] == ["machine-learning", "ml-ops"]
    assert created["status"] == "unread"
    assert created["read_at"] is None

    fetched = client.get(f"/api/articles/{created['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["url"] == "https://example.com/rivers"


def test_duplicate_url_conflicts(client):
    save_article(client, url="https://example.com/same")
    response = client.post(
        "/api/articles",
        json={"url": "https://example.com/same", "title": "Again"},
    )
    assert response.status_code == 409


def test_rejects_bad_url_and_rating(client):
    bad_url = client.post("/api/articles", json={"url": "notaurl", "title": "Nope"})
    assert bad_url.status_code == 422
    bad_rating = client.post(
        "/api/articles",
        json={"url": "https://example.com/x", "title": "Nope", "rating": 6},
    )
    assert bad_rating.status_code == 422


def test_filter_search_and_tag(client):
    first = save_article(
        client,
        url="https://example.com/one",
        title="River towns",
        summary="A travel piece",
        status="reading",
        tags=["Travel"],
    )
    save_article(
        client,
        url="https://example.com/two",
        title="Kernel notes",
        summary="About schedulers",
        status="read",
        rating=5,
        tags=["Systems"],
    )
    by_status = client.get("/api/articles", params={"status": "reading"})
    assert [item["id"] for item in by_status.json()["items"]] == [first["id"]]

    by_query = client.get("/api/articles", params={"q": "scheduler"})
    assert len(by_query.json()["items"]) == 1
    assert by_query.json()["items"][0]["title"] == "Kernel notes"

    by_tag = client.get("/api/articles", params={"tag": "Travel"})
    assert [item["id"] for item in by_tag.json()["items"]] == [first["id"]]


def test_pagination_second_page(client):
    ids = []
    for index in range(3):
        created = save_article(
            client,
            url=f"https://example.com/p{index}",
            title=f"Piece {index}",
        )
        ids.append(created["id"])
    page_one = client.get("/api/articles", params={"page": 1, "per_page": 2})
    page_two = client.get("/api/articles", params={"page": 2, "per_page": 2})
    assert page_one.json()["total"] == 3
    assert page_one.json()["per_page"] == 2
    assert len(page_one.json()["items"]) == 2
    assert [item["id"] for item in page_two.json()["items"]] == [ids[0]]


def test_update_status_sets_and_clears_read_at(client):
    created = save_article(client, url="https://example.com/status", rating=4)
    marked = client.patch(
        f"/api/articles/{created['id']}",
        json={"status": "read", "tags": ["Fresh"]},
    )
    assert marked.status_code == 200
    body = marked.json()
    assert body["status"] == "read"
    assert body["read_at"] is not None
    assert body["tags"] == ["fresh"]
    assert body["rating"] == 4

    cleared = client.patch(
        f"/api/articles/{created['id']}",
        json={"status": "reading", "rating": None, "summary": None},
    )
    assert cleared.json()["read_at"] is None
    assert cleared.json()["rating"] is None
    assert cleared.json()["summary"] is None


def test_delete_article_and_orphan_tag(client):
    created = save_article(client, url="https://example.com/gone", tags=["Temporary"])
    assert client.get("/api/tags").json()["tags"] == ["temporary"]
    deleted = client.delete(f"/api/articles/{created['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/articles/{created['id']}").status_code == 404
    assert client.get("/api/tags").json()["tags"] == []


def test_stats_average_and_histogram(client):
    empty = client.get("/api/stats")
    assert empty.json()["average_rating"] is None
    assert empty.json()["rating_histogram"] == {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}

    save_article(client, url="https://example.com/a", status="read", rating=5)
    save_article(client, url="https://example.com/b", status="unread", rating=4)
    save_article(client, url="https://example.com/c", status="reading")
    body = client.get("/api/stats").json()
    assert body["read"] == 1
    assert body["unread"] == 1
    assert body["reading"] == 1
    assert body["average_rating"] == 4.5
    assert body["rating_histogram"]["5"] == 1
    assert body["rating_histogram"]["4"] == 1
    assert body["rating_histogram"]["3"] == 0
