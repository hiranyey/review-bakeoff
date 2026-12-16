"""Article persistence."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from app.helpers import excerpt, normalize_tag, page_window, word_count


class DuplicateArticle(Exception):
    """Raised when a URL is already saved."""


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _tags_for(conn: sqlite3.Connection, article_id: int) -> list[str]:
    rows = conn.execute(
        """
        SELECT t.name
        FROM tags t
        JOIN article_tags at ON at.tag_id = t.id
        WHERE at.article_id = ?
        ORDER BY t.name
        """,
        (article_id,),
    ).fetchall()
    return [row["name"] for row in rows]


def _serialize(conn: sqlite3.Connection, row: sqlite3.Row) -> dict:
    summary = row["summary"]
    return {
        "id": row["id"],
        "url": row["url"],
        "title": row["title"],
        "summary": summary,
        "excerpt": excerpt(summary, 180),
        "word_count": word_count(summary),
        "status": row["status"],
        "rating": row["rating"],
        "tags": _tags_for(conn, row["id"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "read_at": row["read_at"],
    }


def _set_tags(conn: sqlite3.Connection, article_id: int, names: list[str]) -> None:
    conn.execute("DELETE FROM article_tags WHERE article_id = ?", (article_id,))
    seen: list[str] = []
    for name in names:
        cleaned = normalize_tag(name)
        if not cleaned or cleaned in seen:
            continue
        seen.append(cleaned)
        conn.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (cleaned,))
        tag_id = conn.execute(
            "SELECT id FROM tags WHERE name = ?",
            (cleaned,),
        ).fetchone()["id"]
        conn.execute(
            "INSERT OR IGNORE INTO article_tags (article_id, tag_id) VALUES (?, ?)",
            (article_id, tag_id),
        )
    conn.execute("DELETE FROM tags WHERE id NOT IN (SELECT tag_id FROM article_tags)")


def get_article(conn: sqlite3.Connection, article_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
    if row is None:
        return None
    return _serialize(conn, row)


def list_articles(
    conn: sqlite3.Connection,
    *,
    status: str | None,
    tag: str | None,
    q: str | None,
    page: int,
    per_page: int,
) -> tuple[list[dict], int, int, int]:
    offset, limit = page_window(page, per_page)
    clauses: list[str] = []
    params: list[object] = []
    if status:
        clauses.append("a.status = ?")
        params.append(status)
    if tag:
        clauses.append(
            """
            EXISTS (
                SELECT 1
                FROM article_tags at
                JOIN tags t ON t.id = at.tag_id
                WHERE at.article_id = a.id AND t.name = ?
            )
            """
        )
        params.append(normalize_tag(tag))
    if q and q.strip():
        clauses.append("(a.title LIKE ? OR IFNULL(a.summary, '') LIKE ? OR a.url LIKE ?)")
        like = f"%{q.strip()}%"
        params.extend([like, like, like])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    total = conn.execute(
        f"SELECT COUNT(*) AS n FROM articles a {where}",
        params,
    ).fetchone()["n"]
    rows = conn.execute(
        f"""
        SELECT a.*
        FROM articles a
        {where}
        ORDER BY a.updated_at DESC, a.id DESC
        LIMIT ? OFFSET ?
        """,
        [*params, limit, offset],
    ).fetchall()
    safe_page = offset // limit + 1
    return [_serialize(conn, row) for row in rows], total, safe_page, limit


def create_article(conn: sqlite3.Connection, payload: dict) -> dict:
    now = _now()
    status = payload["status"]
    read_at = now if status == "read" else None
    try:
        cursor = conn.execute(
            """
            INSERT INTO articles (
                url, title, summary, status, rating, created_at, updated_at, read_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["url"],
                payload["title"],
                payload["summary"],
                status,
                payload["rating"],
                now,
                now,
                read_at,
            ),
        )
    except sqlite3.IntegrityError as exc:
        raise DuplicateArticle(payload["url"]) from exc
    article_id = cursor.lastrowid
    _set_tags(conn, article_id, payload.get("tags") or [])
    created = get_article(conn, article_id)
    assert created is not None
    return created


def update_article(conn: sqlite3.Connection, article_id: int, fields: dict) -> dict | None:
    current = conn.execute(
        "SELECT * FROM articles WHERE id = ?",
        (article_id,),
    ).fetchone()
    if current is None:
        return None
    status = fields.get("status", current["status"])
    if status == "read":
        read_at = current["read_at"] or _now()
    else:
        read_at = None
    try:
        conn.execute(
            """
            UPDATE articles
            SET url = ?, title = ?, summary = ?, status = ?, rating = ?,
                updated_at = ?, read_at = ?
            WHERE id = ?
            """,
            (
                fields.get("url", current["url"]),
                fields.get("title", current["title"]),
                fields["summary"] if "summary" in fields else current["summary"],
                status,
                fields["rating"] if "rating" in fields else current["rating"],
                _now(),
                read_at,
                article_id,
            ),
        )
    except sqlite3.IntegrityError as exc:
        raise DuplicateArticle(fields.get("url", current["url"])) from exc
    if "tags" in fields:
        _set_tags(conn, article_id, fields["tags"] or [])
    return get_article(conn, article_id)


def delete_article(conn: sqlite3.Connection, article_id: int) -> bool:
    cursor = conn.execute("DELETE FROM articles WHERE id = ?", (article_id,))
    if cursor.rowcount == 0:
        return False
    conn.execute("DELETE FROM tags WHERE id NOT IN (SELECT tag_id FROM article_tags)")
    return True


def list_tags(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute("SELECT name FROM tags ORDER BY name").fetchall()
    return [row["name"] for row in rows]


def stats(conn: sqlite3.Connection) -> dict:
    counts = {
        row["status"]: row["n"]
        for row in conn.execute(
            "SELECT status, COUNT(*) AS n FROM articles GROUP BY status"
        )
    }
    average = conn.execute(
        "SELECT AVG(rating) AS avg_rating FROM articles WHERE rating IS NOT NULL"
    ).fetchone()["avg_rating"]
    histogram = {str(score): 0 for score in range(1, 6)}
    for row in conn.execute(
        """
        SELECT rating, COUNT(*) AS n
        FROM articles
        WHERE rating IS NOT NULL
        GROUP BY rating
        """
    ):
        histogram[str(row["rating"])] = row["n"]
    return {
        "unread": counts.get("unread", 0),
        "reading": counts.get("reading", 0),
        "read": counts.get("read", 0),
        "average_rating": round(average, 2) if average is not None else None,
        "rating_histogram": histogram,
    }
