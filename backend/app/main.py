"""Folio HTTP API."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.db import connect, get_conn, init_db
from app.reading import router as reading_router
from app.repository import (
    DuplicateArticle,
    create_article,
    delete_article,
    get_article,
    list_articles,
    list_tags,
    stats,
    update_article,
)
from app.schemas import ArticleCreate, ArticleOut, ArticlePage, ArticleUpdate, StatsOut, TagList


@asynccontextmanager
async def _lifespan(_: FastAPI):
    conn = connect()
    try:
        init_db(conn)
    finally:
        conn.close()
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Folio", lifespan=_lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(reading_router)

    @app.get("/api/health")
    def health() -> dict:
        return {"ok": True}

    @app.get("/api/articles", response_model=ArticlePage)
    def read_articles(
        status: str | None = Query(default=None, pattern="^(unread|reading|read)$"),
        tag: str | None = None,
        q: str | None = None,
        page: int = Query(default=1, ge=1),
        per_page: int = Query(default=20, ge=1, le=50),
        conn=Depends(get_conn),
    ) -> dict:
        items, total, safe_page, limit = list_articles(
            conn,
            status=status,
            tag=tag,
            q=q,
            page=page,
            per_page=per_page,
        )
        return {"items": items, "page": safe_page, "per_page": limit, "total": total}

    @app.post("/api/articles", response_model=ArticleOut, status_code=201)
    def post_article(payload: ArticleCreate, conn=Depends(get_conn)) -> dict:
        try:
            return create_article(conn, payload.model_dump())
        except DuplicateArticle:
            raise HTTPException(status_code=409, detail="An article with that URL is already saved")

    @app.get("/api/articles/{article_id}", response_model=ArticleOut)
    def read_article(article_id: int, conn=Depends(get_conn)) -> dict:
        article = get_article(conn, article_id)
        if article is None:
            raise HTTPException(status_code=404, detail="Article not found")
        return article

    @app.patch("/api/articles/{article_id}", response_model=ArticleOut)
    def patch_article(article_id: int, payload: ArticleUpdate, conn=Depends(get_conn)) -> dict:
        try:
            updated = update_article(
                conn,
                article_id,
                payload.model_dump(exclude_unset=True),
            )
        except DuplicateArticle:
            raise HTTPException(status_code=409, detail="An article with that URL is already saved")
        if updated is None:
            raise HTTPException(status_code=404, detail="Article not found")
        return updated

    @app.delete("/api/articles/{article_id}", status_code=204)
    def remove_article(article_id: int, conn=Depends(get_conn)) -> None:
        if not delete_article(conn, article_id):
            raise HTTPException(status_code=404, detail="Article not found")

    @app.get("/api/tags", response_model=TagList)
    def read_tags(conn=Depends(get_conn)) -> dict:
        return {"tags": list_tags(conn)}

    @app.get("/api/stats", response_model=StatsOut)
    def read_stats(conn=Depends(get_conn)) -> dict:
        return stats(conn)

    return app


app = create_app()
