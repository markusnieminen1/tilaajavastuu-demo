import json

MAX_DEPTH = 5


def storable(value):
    """PostgreSQL stores no NUL characters or lone surrogates, and jsonb no NaN or Infinity."""
    if depth(value) > MAX_DEPTH:
        raise ValueError(f"Nested deeper than {MAX_DEPTH} levels")
    encoded = json.dumps(value, ensure_ascii=False, allow_nan=False)
    encoded.encode()
    # An escaped NUL, as opposed to a backslash that happens to be followed by u0000.
    if "\\u0000" in encoded.replace("\\\\", ""):
        raise ValueError("NUL characters are not allowed")
    return value


def depth(value) -> int:
    """Stops counting past the limit, so that no input can exhaust the stack."""
    levels, layer = 0, [value]
    while layer and levels <= MAX_DEPTH:
        layer = [child for item in layer for child in children(item)]
        levels += bool(layer)
    return levels


def children(value) -> list:
    if isinstance(value, dict):
        return list(value.values())
    return value if isinstance(value, list) else []
