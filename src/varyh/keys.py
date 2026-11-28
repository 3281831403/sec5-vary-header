"""Vary header normalization and cache key derivation.

A shared cache must key a stored response on exactly the request fields named
by Vary, with normalized field names and values, and must refuse to reuse a
response when a wildcard or a sensitive field is involved.
"""

from __future__ import annotations


def _header_items(headers):
    """Yield ``(name, value)`` pairs from a mapping or a sequence of pairs."""
    if not headers:
        return []
    if hasattr(headers, "items"):
        return list(headers.items())
    return list(headers)


def parse_vary(value):
    """Return the normalized list of field names named by a Vary value.

    Values are split on commas, each piece is stripped and lowercased, empty
    pieces are dropped, and duplicate field names keep only their first
    occurrence.  A wildcard anywhere yields exactly ``["*"]``.
    """
    if value is None:
        return []
    names = []
    seen = set()
    for piece in str(value).split(","):
        name = piece.strip().lower()
        if not name:
            continue
        if name == "*":
            return ["*"]
        if name in seen:
            continue
        seen.add(name)
        names.append(name)
    return names


def _lookup(headers, name):
    """Return every value for ``name`` in order, or ``None`` if absent.

    Header names are compared case-insensitively.  A header that is present
    but empty yields an empty list, which is distinct from ``None``.
    """
    target = str(name).lower()
    found = None
    for key, value in _header_items(headers):
        if str(key).lower() != target:
            continue
        if found is None:
            found = []
        if isinstance(value, (list, tuple)):
            found.extend(str(item) for item in value)
        else:
            found.append(str(value))
    return found


def _normalize(values):
    """Normalize all of a field's values into a single lowercase value."""
    pieces = []
    for piece in ",".join(values).split(","):
        piece = piece.strip().lower()
        if piece:
            pieces.append(piece)
    return ",".join(pieces)


def cache_key(request_headers, vary, policy=None):
    """Return the cache key for a response, or ``None`` if uncacheable."""
    names = parse_vary(vary)
    if names == ["*"]:
        return None

    blocked = []
    if policy:
        for item in policy.get("uncacheable", []) or []:
            blocked.append(str(item).strip().lower())
    for name in blocked:
        if _lookup(request_headers, name) is not None:
            return None

    parts = []
    for name in sorted(names):
        values = _lookup(request_headers, name)
        if values is None:
            parts.append(name)
        else:
            parts.append(name + "=" + _normalize(values))
    return "&".join(parts)


def merge_vary(a, b):
    """Return the merged Vary value for two responses."""
    left = parse_vary(a)
    right = parse_vary(b)
    if left == ["*"] or right == ["*"]:
        return ["*"]
    return sorted(set(left) | set(right))


def check_response(vary, headers):
    """Return the sorted problems seen for one response and request pair."""
    names = parse_vary(vary)
    if names == ["*"]:
        return ["wildcard"]
    problems = ["missing:" + name for name in names if _lookup(headers, name) is None]
    return sorted(problems)


def batch_key(items):
    """Derive one key per ``(request_headers, vary, policy)`` item."""
    results = []
    for headers, vary, *rest in items:
        policy = rest[0] if rest else None
        results.append(cache_key(headers, vary, policy))
    return results
