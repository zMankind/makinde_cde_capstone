"""Column-name normalisation for the raw layer.

Raw stays raw: we only normalise column NAMES (so every source lands with
consistent snake_case headers); values are never touched here.
"""

import re


def to_snake_case(name: str) -> str:
    """'Order ID ' -> 'order_id', 'placedAt' -> 'placed_at', 'Line-Total(€)' -> 'line_total'."""
    s = str(name).strip()
    # Keep one leading underscore: it marks our lineage columns (_loaded_at, _source_file, ...).
    prefix = "_" if s.startswith("_") else ""
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)  # camelCase -> camel_Case
    s = re.sub(r"[^0-9a-zA-Z]+", "_", s)  # spaces, dashes, symbols -> _
    s = re.sub(r"_+", "_", s).strip("_").lower()
    if not s:
        s = "unnamed"
    if s[0].isdigit() and not prefix:  # Snowflake identifiers can't start with a digit
        s = f"col_{s}"
    return prefix + s


def normalise_columns(columns) -> list[str]:
    """Snake-case every column and de-duplicate collisions ('Email', 'email ' -> email, email_2)."""
    seen: dict[str, int] = {}
    out = []
    for col in columns:
        base = to_snake_case(col)
        seen[base] = seen.get(base, 0) + 1
        out.append(base if seen[base] == 1 else f"{base}_{seen[base]}")
    return out
