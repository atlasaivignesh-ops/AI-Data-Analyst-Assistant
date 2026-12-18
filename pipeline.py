"""Text-to-SQL pipeline: generate -> validate -> execute -> self-correct on failure."""
from dataclasses import dataclass, field
from typing import Callable, Optional

import pandas as pd

from db import run_query
from safety import validate_sql


@dataclass
class Result:
    sql: str = ""
    df: Optional[pd.DataFrame] = None
    error: str = ""
    attempts: list = field(default_factory=list)   # [(sql, error)] for transparency


def answer_question(question: str, conn, schema: str, history: list,
                    generate_sql: Callable, max_retries: int = 2) -> Result:
    res = Result()
    prev_sql, err = None, None
    for _ in range(max_retries + 1):
        raw = generate_sql(question, schema, history, prev_sql, err)
        if raw == "CANNOT_ANSWER":
            res.error = "This question can't be answered from the available data."
            return res
        ok, cleaned, reason = validate_sql(raw)
        if not ok:
            prev_sql, err = raw, reason
            res.attempts.append((raw, reason))
            continue
        try:
            res.df, res.sql = run_query(conn, cleaned), cleaned
            return res
        except Exception as e:  # SQL error -> feed back to the LLM
            prev_sql, err = cleaned, str(e)
            res.attempts.append((cleaned, str(e)))
    res.error = f"Could not produce a working query. Last error: {err}"
    return res
