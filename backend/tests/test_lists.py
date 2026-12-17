from tests.conftest import save_article


def test_create_list_and_reject_duplicate_name(client):
    created = client.post(
        "/api/lists",
        json={"name": "  Monday  ", "description": "   "},
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["name"] == "Monday"
    assert body["description"] is None
    assert body["article_count"] == 0
    again = client.post("/api/lists", json={"name": "monday"})
    assert again.status_code == 409


def test_add_articles_search_and_progress(client):
    finished = save_article(
        client,
        url="https://example.com/listed",
        title="Listed piece",
        status="read",
    )
    other = save_article(
        client,
        url="https://example.com/other",
        title="Other piece",
        summary=None,
    )
    created = client.post(
        "/api/lists",
        json={"name": "Evening", "description": "Quiet reads"},
    )
    list_id = created.json()["id"]
    first = client.post(
        f"/api/lists/{list_id}/articles",
        json={"article_id": finished["id"]},
    )
    assert first.status_code == 201, first.text
    second = client.post(
        f"/api/lists/{list_id}/articles",
        json={"article_id": other["id"]},
    )
    assert second.status_code == 201, second.text
    duplicate = client.post(
        f"/api/lists/{list_id}/articles",
        json={"article_id": finished["id"]},
    )
    assert duplicate.status_code == 409

    detail = client.get(f"/api/lists/{list_id}")
    assert detail.status_code == 200
    body = detail.json()
    assert {item["article_id"] for item in body["items"]} == {finished["id"], other["id"]}
    assert body["article_count"] == 2
    assert body["read_count"] == 1
    assert body["item_total"] == 2

    found = client.get("/api/lists", params={"q": "Even"})
    assert [item["id"] for item in found.json()["items"]] == [list_id]
    missing = client.get("/api/lists", params={"q": "nope"})
    assert missing.json()["items"] == []


def test_sort_by_name(client):
    client.post("/api/lists", json={"name": "Zebra"})
    client.post("/api/lists", json={"name": "Alpha"})
    listed = client.get("/api/lists", params={"sort": "name"})
    assert [item["name"] for item in listed.json()["items"]] == ["Alpha", "Zebra"]
    fallback = client.get("/api/lists", params={"sort": "nope"})
    assert fallback.status_code == 200
    assert {item["name"] for item in fallback.json()["items"]} == {"Alpha", "Zebra"}


def test_highlight_with_note_and_blank_body(client):
    article = save_article(client, url="https://example.com/hl")
    created = client.post(
        f"/api/articles/{article['id']}/highlights",
        json={"body": "  The river was high.  ", "note": "  opening  "},
    )
    assert created.status_code == 201, created.text
    assert created.json()["body"] == "The river was high."
    assert created.json()["note"] == "opening"
    listed = client.get(f"/api/articles/{article['id']}/highlights")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == created.json()["id"]

    empty = client.post(
        f"/api/articles/{article['id']}/highlights",
        json={"body": "   \n  ", "note": "kept"},
    )
    assert empty.status_code == 400
    missing = client.post(
        "/api/articles/999/highlights",
        json={"body": "Nope", "note": "x"},
    )
    assert missing.status_code == 404


def test_remove_article_and_delete_list(client):
    article = save_article(client, url="https://example.com/rm")
    list_id = client.post("/api/lists", json={"name": "Temp"}).json()["id"]
    added = client.post(
        f"/api/lists/{list_id}/articles",
        json={"article_id": article["id"]},
    )
    assert added.status_code == 201
    removed = client.delete(f"/api/lists/{list_id}/articles/{article['id']}")
    assert removed.status_code == 204
    assert client.get(f"/api/lists/{list_id}").json()["article_count"] == 0
    assert client.delete(f"/api/lists/{list_id}").status_code == 204
    assert client.get(f"/api/lists/{list_id}").status_code == 404


def test_deleting_an_article_drops_it_from_lists(client):
    article = save_article(client, url="https://example.com/cascade")
    list_id = client.post("/api/lists", json={"name": "Shelf"}).json()["id"]
    client.post(f"/api/lists/{list_id}/articles", json={"article_id": article["id"]})
    assert client.delete(f"/api/articles/{article['id']}").status_code == 204
    assert client.get(f"/api/lists/{list_id}").json()["items"] == []
