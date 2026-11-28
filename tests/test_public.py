"""Public smoke tests for Vary handling."""

from __future__ import annotations

from varyh import batch_key, cache_key, merge_vary, parse_vary


def test_field_names_are_canonicalized() -> None:
    assert parse_vary("Accept, Accept-Encoding") == ["accept", "accept-encoding"]


def test_values_are_normalized_before_keying() -> None:
    key = cache_key({"Accept-Encoding": "gzip, br"}, "Accept-Encoding", {})
    assert key == "accept-encoding=gzip,br"


def test_merging_two_responses_keeps_every_field() -> None:
    assert merge_vary("accept", "accept-encoding") == ["accept", "accept-encoding"]


def test_wildcard_response_is_not_cacheable() -> None:
    assert cache_key({}, "*", {}) is None


def test_batch_items_use_their_own_headers() -> None:
    items = [({"Accept": "a"}, "Accept", {}), ({"Accept": "b"}, "Accept", {})]
    assert batch_key(items) == ["accept=a", "accept=b"]