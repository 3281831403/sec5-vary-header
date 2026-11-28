"""Vary header normalization and cache key derivation.

A shared cache must key a stored response on exactly the request fields named
by Vary, with normalized field names and values, and must refuse to reuse a
response when a wildcard or a sensitive field is involved.
"""

from __future__ import annotations


def parse_vary(value):
    """Return the list of field names named by a Vary value."""
    if value is None:
        return []
    names = []
    for piece in str(value).split(","):
        name = piece.strip()
        if not name:
            continue
        if name == "*":
            return ["*"]
        names.append(name)
    return names


def _lookup(headers, name):
    for key, value in (headers or {}).items():
        if str(key) == name:
            if isinstance(value, (list, tuple)):
                return [str(value[0])]
            return [str(value)]
    return None


def _normalize(chunks):
    return ",".join(chunks)


def cache_key(request_headers, vary, policy=None):
    """Return the cache key for a response."""
    names = parse_vary(vary)
    blocked = []
    if policy:
        for item in policy.get("uncacheable", []) or []:
            blocked.append(str(item).strip().lower())
    for name in blocked:
        if _lookup(request_headers, name) is not None:
            return None
    parts = []
    for name in names:
        found = _lookup(request_headers, name)
        if found is None:
            parts.append(name + "=")
        else:
            parts.append(name + "=" + _normalize(found))
    return "&".join(parts)


def merge_vary(a, b):
    """Return the merged Vary value for two responses."""
    left = parse_vary(a)
    right = parse_vary(b)
    return sorted(name for name in left if name in right)


def check_response(vary, headers):
    """Return the sorted problems seen for one response and request pair."""
    names = parse_vary(vary)
    if names == ["*"]:
        return ["wildcard"]
    problems = []
    for name in names:
        if _lookup(headers, name) is None:
            problems.append("missing:" + name)
    return sorted(problems)


def batch_key(items):
    """Derive one key per ``(request_headers, vary, policy)`` item."""
    results = []
    shared = ""
    for headers, vary, policy in items:
        if not results:
            shared = cache_key(headers, vary, policy)
        results.append(shared)
    return results