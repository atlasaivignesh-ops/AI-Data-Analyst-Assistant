# 📊 AI Data Analyst Assistant

Chat with any database in plain English. An LLM turns your question into **safe, read-only SQL**, runs it, shows the table + chart, and explains the answer.

## Features
- **Text-to-SQL** with schema-aware prompting (tables, columns, foreign keys, sample rows)
- **Self-correction loop** – if the SQL fails, the error is fed back to the LLM (up to 2 retries)
- **Safety layer** – single `SELECT` only, forbidden keywords blocked, DB opened read-only (defence in depth)
- **Follow-up questions** – remembers previous questions/SQL ("now show only Hyderabad")
- **Auto charts**, CSV download, "SQL used" transparency
- **Bring your own data** – sample e-commerce DB, CSV uploads, or SQLite file
- **Multi-provider** – Gemini (free tier) or Claude

## Run it
```bash
pip install -r requirements.txt
export GEMINI_API_KEY=your_key      # or ANTHROPIC_API_KEY, or paste in the sidebar
streamlit run app.py
```
Tests: `pytest -q`

## Try these questions (sample DB)
- Which product category earns the most revenue?
- Show monthly sales trend for 2025
- Top 5 customers by total spend
- What % of orders were cancelled or returned, by city?
- Now only for Hyderabad  *(follow-up)*

## Architecture
```
Question ─► LLM (schema + history) ─► SQL ─► Safety validator ─► Read-only DB
              ▲                                   │ fail            │
              └──────── error fed back ◄──────────┴─────────────────┘
                                                                    ▼
                                        Table + chart + LLM explanation
```

## Files
| File | Purpose |
|---|---|
| `app.py` | Streamlit UI |
| `pipeline.py` | generate → validate → execute → retry |
| `llm.py` | prompts + Gemini/Claude adapters |
| `safety.py` | SQL validator |
| `db.py` | connections, schema extraction, query runner |
| `seed_sample_db.py` | builds the demo database |

## Ideas to extend
RAG over a business glossary (e.g. "active customer" definitions) · Postgres/MySQL support · query caching · evaluation set of question→SQL pairs with accuracy score
