"""LLM layer: prompt building + provider adapters (Gemini, Claude)."""
import re

SYSTEM_PROMPT = """You are an expert data analyst who writes SQLite SQL.

Rules:
- Use ONLY the tables and columns in the schema below. Never invent columns.
- Write ONE read-only SELECT query (CTEs with WITH are fine). Never modify data.
- SQLite dialect: use strftime() for dates, || for string concat, no ILIKE.
- Give columns readable aliases. Add ORDER BY when ranking, and LIMIT for "top N".
- If the question cannot be answered from this schema, reply with exactly: CANNOT_ANSWER
- Reply with the SQL only, inside a ```sql code block. No explanation.

SCHEMA:
{schema}
"""

EXPLAIN_PROMPT = """You are a helpful data analyst. The user asked: "{question}"
The SQL used was:
{sql}

Result (CSV, possibly truncated):
{data}

In 2-4 plain-English sentences, answer the question using the numbers above and
mention one notable insight. Do not repeat the SQL."""


def build_sql_prompt(question, history, prev_sql=None, error=None):
    parts = []
    for q, s in history[-3:]:
        parts.append(f"Earlier question: {q}\nEarlier SQL: {s}")
    parts.append(f"Question: {question}")
    if prev_sql and error:
        parts.append(f"Your previous SQL failed.\nSQL: {prev_sql}\nError: {error}\n"
                     "Fix it and return the corrected SQL.")
    return "\n\n".join(parts)


def extract_sql(text: str) -> str:
    text = text.strip()
    if "CANNOT_ANSWER" in text:
        return "CANNOT_ANSWER"
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, flags=re.S | re.I)
    return (m.group(1) if m else text).strip()


class LLMClient:
    def __init__(self, provider: str, api_key: str, model: str):
        self.provider, self.model = provider, model
        if provider == "Gemini":
            from google import genai
            self._client = genai.Client(api_key=api_key)
        elif provider == "Claude":
            import anthropic
            self._client = anthropic.Anthropic(api_key=api_key)
        else:
            raise ValueError(f"Unknown provider: {provider}")

    def _complete(self, system: str, user: str) -> str:
        if self.provider == "Gemini":
            from google.genai import types
            resp = self._client.models.generate_content(
                model=self.model, contents=user,
                config=types.GenerateContentConfig(system_instruction=system, temperature=0))
            return resp.text or ""
        resp = self._client.messages.create(
            model=self.model, max_tokens=1000, temperature=0, system=system,
            messages=[{"role": "user", "content": user}])
        return "".join(b.text for b in resp.content if b.type == "text")

    def generate_sql(self, question, schema, history, prev_sql=None, error=None) -> str:
        raw = self._complete(SYSTEM_PROMPT.format(schema=schema),
                             build_sql_prompt(question, history, prev_sql, error))
        return extract_sql(raw)

    def explain(self, question, sql, df) -> str:
        data = df.head(20).to_csv(index=False)
        return self._complete("You are a concise, accurate data analyst.",
                              EXPLAIN_PROMPT.format(question=question, sql=sql, data=data)).strip()
