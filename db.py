"""Database helpers: connect read-only, describe the schema for the LLM, run queries."""
import re
import sqlite3
from pathlib import Path

import pandas as pd


def connect_sqlite_readonly(path: str) -> sqlite3.Connection:
    uri = f"file:{Path(path).resolve()}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


def _clean_name(name: str) -> str:
    name = re.sub(r"\.[^.]+$", "", name)
    name = re.sub(r"\W+", "_", name).strip("_").lower()
    return name or "table1"


def connect_from_dataframes(frames: dict[str, pd.DataFrame]) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    for name, df in frames.items():
        df = df.copy()
        df.columns = [re.sub(r"\W+", "_", str(c)).strip("_").lower() for c in df.columns]
        df.to_sql(_clean_name(name), conn, index=False, if_exists="replace")
    conn.execute("PRAGMA query_only = ON")
    return conn


def get_schema(conn: sqlite3.Connection, sample_rows: int = 3) -> str:
    """Compact schema text: columns, foreign keys and a few sample rows per table."""
    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    parts = []
    for t in tables:
        cols = conn.execute(f'PRAGMA table_info("{t}")').fetchall()
        col_txt = ", ".join(f"{c[1]} {c[2] or 'TEXT'}" for c in cols)
        parts.append(f"TABLE {t} ({col_txt})")
        for fk in conn.execute(f'PRAGMA foreign_key_list("{t}")').fetchall():
            parts.append(f"  FOREIGN KEY {t}.{fk[3]} -> {fk[2]}.{fk[4]}")
        rows = conn.execute(f'SELECT * FROM "{t}" LIMIT {sample_rows}').fetchall()
        for r in rows:
            parts.append("  sample: " + " | ".join(str(v) for v in r))
    return "\n".join(parts)


def run_query(conn: sqlite3.Connection, sql: str, max_rows: int = 500) -> pd.DataFrame:
    return pd.read_sql_query(f"SELECT * FROM ({sql}) LIMIT {int(max_rows)}", conn)
