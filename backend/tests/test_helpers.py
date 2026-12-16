from app.helpers import excerpt, normalize_tag, page_window, word_count


def test_normalize_tag_folds_punctuation_and_case():
    assert normalize_tag("  Machine Learning ") == "machine-learning"
    assert normalize_tag("ML/Ops") == "ml-ops"
    assert normalize_tag("---") == ""
    assert normalize_tag(None) == ""


def test_page_window_is_offset_and_limit():
    assert page_window(1, 10) == (0, 10)
    assert page_window(2, 10) == (10, 10)
    assert page_window(3, 10) == (20, 10)


def test_page_window_clamps_page_and_size():
    assert page_window(0, 999) == (0, 50)
    assert page_window(-4, 0) == (0, 1)


def test_excerpt_includes_ellipsis_in_the_limit():
    shortened = excerpt("abcdefghij", 5)
    assert shortened.endswith("…")
    assert len(shortened) <= 5
    assert excerpt("short", 10) == "short"
    assert excerpt(None, 10) == ""
    assert excerpt("hello", 0) == ""


def test_word_count():
    assert word_count(None) == 0
    assert word_count("   ") == 0
    assert word_count("two words") == 2
