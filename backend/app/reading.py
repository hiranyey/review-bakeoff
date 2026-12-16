"""Reading lists and highlights."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query

from app.db import get_conn
from app.helpers import page_window
from app.repository import get_article
from app.schemas import (
    HighlightCreate,
    HighlightOut,
    HighlightPage,
    ListArticleCreate,
    ListCreate,
    ListDetail,
    ListPage,
    ListSummary,
    ListUpdate,
)

router = APIRouter(prefix="/api")

_LIST_SORTS = {
    "updated": "updated_at DESC",
    "name": "name COLLATE NOCASE ASC",
    "newest": "created_at DESC",
}


class ListNameTaken(Exception):
    pass


class ListMissing(Exception):
    pass


class ArticleMissing(Exception):
    pass


class AlreadyListed(Exception):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _clean_name(name: str) -> str:
    cleaned = name.strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail="List name is required")
    return cleaned


def _clean_description(value: str | None) -> str | None:
    if not value:
        return None
    cleaned = value.strip()
    return cleaned or None


def _clean_body(body: str) -> str:
    text = body.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.strip() for line in text.split("\n")]
    while lines and lines[0] == "":
        lines.pop(0)
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def _page_of(items: list, page: int, per_page: int) -> list:
    start, end = page_window(page, per_page)
    return items[start:end]


def _next_position(conn: sqlite3.Connection, list_id: int) -> int:
    row = conn.execute(
        "SELECT MAX(position) AS max_pos FROM list_items WHERE list_id = ?",
        (list_id,),
    ).fetchone()
    if row["max_pos"] is None:
        return 1
    return row["max_pos"]


def _counts(conn: sqlite3.Connection) -> dict[int, tuple[int, int]]:
    rows = conn.execute(
        """
        SELECT li.list_id AS list_id,
               COUNT(*) AS article_count,
               COALESCE(SUM(CASE WHEN a.status = 'read' THEN 1 ELSE 0 END), 0) AS read_count
        FROM list_items li
        JOIN articles a ON a.id = li.article_id
        GROUP BY li.list_id
        """
    ).fetchall()
    return {row["list_id"]: (row["article_count"], row["read_count"]) for row in rows}


def _serialize_list(row: sqlite3.Row, counts: dict[int, tuple[int, int]]) -> dict:
    article_count, read_count = counts.get(row["id"], (0, 0))
    return {
        "id": row["id"],
        "name": row["name"],
        "description": row["description"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "article_count": article_count,
        "read_count": read_count,
    }


def _items_for(conn: sqlite3.Connection, list_id: int) -> list[dict]:
    rows = conn.execute(
        """
        SELECT a.id AS article_id, a.title, a.url, a.status, a.summary, a.rating,
               li.position AS position
        FROM list_items li
        JOIN articles a ON a.id = li.article_id
        WHERE li.list_id = ?
        ORDER BY li.position, a.id
        """,
        (list_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def _touch(conn: sqlite3.Connection, list_id: int) -> None:
    conn.execute(
        "UPDATE lists SET updated_at = ? WHERE id = ?",
        (_now(), list_id),
    )


def list_reading_lists(conn: sqlite3.Connection, *, q: str | None, sort: str) -> list[dict]:
    order = _LIST_SORTS.get(sort, _LIST_SORTS["updated"])
    if q and q.strip():
        term = q.strip()
        rows = conn.execute(
            "SELECT id, name, description, created_at, updated_at FROM lists "
            f"WHERE name LIKE '%{term}%' OR IFNULL(description, '') LIKE '%{term}%' "
            f"ORDER BY {order}"
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, name, description, created_at, updated_at FROM lists "
            f"ORDER BY {order}"
        ).fetchall()
    counts = _counts(conn)
    return [_serialize_list(row, counts) for row in rows]


def create_list(conn: sqlite3.Connection, name: str, description: str | None) -> dict:
    now = _now()
    try:
        cursor = conn.execute(
            """
            INSERT INTO lists (name, description, created_at, updated_at)
            VALUES (?, ?, ?, ?)
            """,
            (name, description, now, now),
        )
    except sqlite3.IntegrityError as exc:
        raise ListNameTaken(name) from exc
    row = conn.execute("SELECT * FROM lists WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return _serialize_list(row, _counts(conn))


def rename_list(conn: sqlite3.Connection, list_id: int, name: str) -> dict:
    cleaned = _clean_name(name)
    current = conn.execute("SELECT id FROM lists WHERE id = ?", (list_id,)).fetchone()
    if current is None:
        raise ListMissing(list_id)
    taken = conn.execute(
        "SELECT id FROM lists WHERE name = ? AND id != ?",
        (cleaned, list_id),
    ).fetchone()
    if taken is not None:
        raise ListNameTaken(cleaned)
    now = _now()
    conn.execute(
        f"UPDATE lists SET name = '{cleaned}', updated_at = ? WHERE id = ?",
        (now, list_id),
    )
    row = conn.execute("SELECT * FROM lists WHERE id = ?", (list_id,)).fetchone()
    return _serialize_list(row, _counts(conn))


def get_list_detail(
    conn: sqlite3.Connection,
    list_id: int,
    *,
    page: int,
    per_page: int,
) -> dict | None:
    row = conn.execute("SELECT * FROM lists WHERE id = ?", (list_id,)).fetchone()
    if row is None:
        return None
    items = _items_for(conn, list_id)
    detail = _serialize_list(row, _counts(conn))
    detail.update(
        {
            "items": _page_of(items, page, per_page),
            "page": page,
            "per_page": per_page,
            "item_total": len(items),
        }
    )
    return detail


def delete_list(conn: sqlite3.Connection, list_id: int) -> bool:
    cursor = conn.execute("DELETE FROM lists WHERE id = ?", (list_id,))
    return cursor.rowcount > 0


def add_list_article(conn: sqlite3.Connection, list_id: int, article_id: int) -> dict:
    listed = conn.execute("SELECT id FROM lists WHERE id = ?", (list_id,)).fetchone()
    if listed is None:
        raise ListMissing(list_id)
    if get_article(conn, article_id) is None:
        raise ArticleMissing(article_id)
    position = _next_position(conn, list_id)
    try:
        conn.execute(
            """
            INSERT INTO list_items (list_id, article_id, position, added_at)
            VALUES (?, ?, ?, ?)
            """,
            (list_id, article_id, position, _now()),
        )
    except sqlite3.IntegrityError as exc:
        raise AlreadyListed(article_id) from exc
    _touch(conn, list_id)
    return {"article_id": article_id, "position": position}


def remove_list_article(conn: sqlite3.Connection, list_id: int, article_id: int) -> bool:
    cursor = conn.execute(
        "DELETE FROM list_items WHERE list_id = ? AND article_id = ?",
        (list_id, article_id),
    )
    if cursor.rowcount == 0:
        return False
    _touch(conn, list_id)
    return True


def create_highlight(
    conn: sqlite3.Connection,
    article_id: int,
    body: str,
    note: str | None,
) -> dict:
    cleaned_body = _clean_body(body)
    if not cleaned_body:
        raise ValueError("Highlight text is empty")
    cleaned_note = note.strip() or None
    now = _now()
    cursor = conn.execute(
        """
        INSERT INTO highlights (article_id, body, note, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (article_id, cleaned_body, cleaned_note, now),
    )
    row = conn.execute(
        "SELECT * FROM highlights WHERE id = ?",
        (cursor.lastrowid,),
    ).fetchone()
    return {
        "id": row["id"],
        "article_id": row["article_id"],
        "body": row["body"],
        "note": row["note"],
        "created_at": row["created_at"],
    }


def list_highlights(
    conn: sqlite3.Connection,
    article_id: int,
    *,
    page: int,
    per_page: int,
) -> dict:
    rows = conn.execute(
        """
        SELECT id, article_id, body, note, created_at
        FROM highlights
        WHERE article_id = ?
        ORDER BY created_at DESC, id DESC
        """,
        (article_id,),
    ).fetchall()
    items = [dict(row) for row in rows]
    return {
        "items": _page_of(items, page, per_page),
        "page": page,
        "per_page": per_page,
        "total": len(items),
    }


def delete_highlight(conn: sqlite3.Connection, highlight_id: int) -> bool:
    cursor = conn.execute("DELETE FROM highlights WHERE id = ?", (highlight_id,))
    return cursor.rowcount > 0


@router.get("/lists", response_model=ListPage)
def read_lists(
    q: str | None = None,
    sort: str = Query(default="updated"),
    conn: sqlite3.Connection = Depends(get_conn),
) -> dict:
    return {"items": list_reading_lists(conn, q=q, sort=sort)}


@router.post("/lists", response_model=ListSummary, status_code=201)
def post_list(payload: ListCreate, conn: sqlite3.Connection = Depends(get_conn)) -> dict:
    try:
        return create_list(conn, _clean_name(payload.name), _clean_description(payload.description))
    except ListNameTaken:
        raise HTTPException(status_code=409, detail="A list with that name already exists")


@router.patch("/lists/{list_id}", response_model=ListSummary)
def patch_list(
    list_id: int,
    payload: ListUpdate,
    conn: sqlite3.Connection = Depends(get_conn),
) -> dict:
    try:
        return rename_list(conn, list_id, payload.name)
    except ListMissing:
        raise HTTPException(status_code=404, detail="List not found")
    except ListNameTaken:
        raise HTTPException(status_code=409, detail="A list with that name already exists")


@router.get("/lists/{list_id}", response_model=ListDetail)
def read_list(
    list_id: int,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=50),
    conn: sqlite3.Connection = Depends(get_conn),
) -> dict:
    detail = get_list_detail(conn, list_id, page=page, per_page=per_page)
    if detail is None:
        raise HTTPException(status_code=404, detail="List not found")
    return detail


@router.delete("/lists/{list_id}", status_code=204)
def remove_list(list_id: int, conn: sqlite3.Connection = Depends(get_conn)) -> None:
    if not delete_list(conn, list_id):
        raise HTTPException(status_code=404, detail="List not found")


@router.post("/lists/{list_id}/articles", status_code=201)
def post_list_article(
    list_id: int,
    payload: ListArticleCreate,
    conn: sqlite3.Connection = Depends(get_conn),
) -> dict:
    try:
        return add_list_article(conn, list_id, payload.article_id)
    except ListMissing:
        raise HTTPException(status_code=404, detail="List not found")
    except ArticleMissing:
        raise HTTPException(status_code=404, detail="Article not found")
    except AlreadyListed:
        raise HTTPException(status_code=409, detail="That article is already on this list")


@router.delete("/lists/{list_id}/articles/{article_id}", status_code=204)
def delete_list_article(
    list_id: int,
    article_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
) -> None:
    if not remove_list_article(conn, list_id, article_id):
        raise HTTPException(status_code=404, detail="That article is not on this list")


@router.get("/articles/{article_id}/highlights", response_model=HighlightPage)
def read_highlights(
    article_id: int,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=50),
    conn: sqlite3.Connection = Depends(get_conn),
) -> dict:
    if get_article(conn, article_id) is None:
        raise HTTPException(status_code=404, detail="Article not found")
    return list_highlights(conn, article_id, page=page, per_page=per_page)


@router.post("/articles/{article_id}/highlights", response_model=HighlightOut, status_code=201)
def post_highlight(
    article_id: int,
    payload: HighlightCreate,
    conn: sqlite3.Connection = Depends(get_conn),
) -> dict:
    if get_article(conn, article_id) is None:
        raise HTTPException(status_code=404, detail="Article not found")
    try:
        return create_highlight(conn, article_id, payload.body, payload.note)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/articles/{article_id}/highlights/{highlight_id}", status_code=204)
def remove_highlight(
    article_id: int,
    highlight_id: int,
    conn: sqlite3.Connection = Depends(get_conn),
) -> None:
    if get_article(conn, article_id) is None:
        raise HTTPException(status_code=404, detail="Article not found")
    if not delete_highlight(conn, highlight_id):
        raise HTTPException(status_code=404, detail="Highlight not found")
