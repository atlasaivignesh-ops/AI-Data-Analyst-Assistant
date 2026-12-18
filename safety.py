"""SQL safety layer: only a single, read-only SELECT is ever allowed to run."""
import re

FORBIDDEN = {
    "insert", "update", "delete", "drop", "alter", "create", "replace",
    "truncate", "attach", "detach", "pragma", "vacuum", "reindex", "grant", "revoke",
}


def _strip_comments(sql: str) -> str:
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    return re.sub(r"--[^\n]*", " ", sql)


def _strip_string_literals(sql: str) -> str:
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def validate_sql(sql: str) -> tuple[bool, str, str]:
    """Return (is_ok, cleaned_sql, reason). `reason` is empty when ok."""
    if not sql or not sql.strip():
        return False, "", "Empty query."
    cleaned = _strip_comments(sql).strip()
    cleaned = cleaned.rstrip(";").strip()
    probe = _strip_string_literals(cleaned).lower()

    if ";" in probe:
        return False, cleaned, "Multiple statements are not allowed."
    if not re.match(r"^(select|with)\b", probe):
        return False, cleaned, "Only SELECT queries are allowed."
    for word in re.findall(r"[a-z_]+", probe):
        if word in FORBIDDEN:
            return False, cleaned, f"Forbidden keyword: {word.upper()}."
    return True, cleaned, ""
