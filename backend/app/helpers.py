"""Pure helpers used by the article API."""

from __future__ import annotations

import re

_TAG_BREAKS = re.compile(r"[^a-z0-9]+")


def normalize_tag(name: str | None) -> str:
    """Fold a tag into lowercase words separated by single hyphens.

    Blank input, and input with no letters or digits, returns an empty string.
    """
    lowered = (name or "").strip().lower()
    return _TAG_BREAKS.sub("-", lowered).strip("-")


def page_window(page: int, per_page: int) -> tuple[int, int]:
    """Return the SQL offset and limit for a 1-based page.

    ``per_page`` is clamped to 1..50. Page numbers below 1 are treated as
    page 1. The first value is how many rows to skip, and the second is
    how many rows to take.
    """
    safe_per_page = max(1, min(int(per_page), 50))
    safe_page = max(1, int(page))
    offset = (safe_page - 1) * safe_per_page
    return offset, safe_per_page


def excerpt(text: str | None, limit: int = 160) -> str:
    """Shorten text to at most ``limit`` characters.

    ``None`` and blank strings become "". When the text is shortened, the
    result ends with one ellipsis character, and that ellipsis counts
    toward ``limit``. A limit below 1 returns an empty string.
    """
    if text is None:
        return ""
    collapsed = " ".join(text.split())
    if not collapsed or limit < 1:
        return ""
    if len(collapsed) <= limit:
        return collapsed
    if limit == 1:
        return "…"
    return collapsed[: limit - 1].rstrip() + "…"


def word_count(text: str | None) -> int:
    """Count whitespace-separated words. ``None`` counts as zero."""
    if not text or not str(text).strip():
        return 0
    return len(str(text).split())
