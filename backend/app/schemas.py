"""Request and response models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

Status = Literal["unread", "reading", "read"]


def _clean_url(value: str) -> str:
    value = value.strip()
    if not value.startswith(("http://", "https://")):
        raise ValueError("URL must start with http:// or https://")
    return value


def _clean_title(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Title is required")
    return value


def _clean_summary(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


class ArticleCreate(BaseModel):
    url: str = Field(min_length=1, max_length=2000)
    title: str = Field(min_length=1, max_length=300)
    summary: str | None = Field(default=None, max_length=4000)
    status: Status = "unread"
    rating: int | None = Field(default=None, ge=1, le=5)
    tags: list[str] = Field(default_factory=list)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        return _clean_url(value)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        return _clean_title(value)

    @field_validator("summary")
    @classmethod
    def validate_summary(cls, value: str | None) -> str | None:
        return _clean_summary(value)


class ArticleUpdate(BaseModel):
    url: str | None = Field(default=None, min_length=1, max_length=2000)
    title: str | None = Field(default=None, min_length=1, max_length=300)
    summary: str | None = Field(default=None, max_length=4000)
    status: Status | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    tags: list[str] | None = None

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_url(value)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_title(value)

    @field_validator("summary")
    @classmethod
    def validate_summary(cls, value: str | None) -> str | None:
        return _clean_summary(value)


class ArticleOut(BaseModel):
    id: int
    url: str
    title: str
    summary: str | None
    excerpt: str
    word_count: int
    status: Status
    rating: int | None
    tags: list[str]
    created_at: str
    updated_at: str
    read_at: str | None


class ArticlePage(BaseModel):
    items: list[ArticleOut]
    page: int
    per_page: int
    total: int


class StatsOut(BaseModel):
    unread: int
    reading: int
    read: int
    average_rating: float | None
    rating_histogram: dict[str, int]


class TagList(BaseModel):
    tags: list[str]


class ListCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)


class ListUpdate(BaseModel):
    name: str


class ListSummary(BaseModel):
    id: int
    name: str
    description: str | None
    created_at: str
    updated_at: str
    article_count: int
    read_count: int


class ListPage(BaseModel):
    items: list[ListSummary]


class ListItemOut(BaseModel):
    article_id: int
    title: str
    url: str
    status: Status
    summary: str | None
    rating: int | None
    position: int


class ListDetail(ListSummary):
    items: list[ListItemOut]
    page: int
    per_page: int
    item_total: int


class ListArticleCreate(BaseModel):
    article_id: int


class HighlightCreate(BaseModel):
    body: str = Field(min_length=1, max_length=4000)
    note: str | None = Field(default=None, max_length=1000)


class HighlightOut(BaseModel):
    id: int
    article_id: int
    body: str
    note: str | None
    created_at: str


class HighlightPage(BaseModel):
    items: list[HighlightOut]
    page: int
    per_page: int
    total: int
