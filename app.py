"""AI Data Analyst Assistant - chat with your database in plain English."""
import os
from pathlib import Path

import pandas as pd
import streamlit as st

import seed_sample_db
from db import connect_from_dataframes, connect_sqlite_readonly, get_schema
from llm import LLMClient
from pipeline import answer_question

st.set_page_config(page_title="AI Data Analyst", page_icon="📊", layout="wide")
st.title("📊 AI Data Analyst Assistant")
st.caption("Ask questions about your data in plain English. The AI writes safe, read-only SQL and explains the result.")

# ---------------- Sidebar: model + data source ----------------
with st.sidebar:
    st.header("⚙️ Settings")
    provider = st.selectbox("LLM provider", ["Gemini", "Claude"])
    default_model = "gemini-2.5-flash" if provider == "Gemini" else "claude-sonnet-5-5"
    model = st.text_input("Model", default_model)
    env_key = os.getenv("GEMINI_API_KEY" if provider == "Gemini" else "ANTHROPIC_API_KEY", "")
    api_key = st.text_input("API key", value=env_key, type="password",
                            help="Kept only in this session. Gemini has a free tier at aistudio.google.com")
    st.divider()
    st.header("🗄️ Data")
    source = st.radio("Source", ["Sample e-commerce DB", "Upload CSV file(s)", "Upload SQLite (.db)"])


@st.cache_resource
def load_sample():
    if not Path("sample.db").exists():
        seed_sample_db.create("sample.db")
    return connect_sqlite_readonly("sample.db")


conn = None
if source == "Sample e-commerce DB":
    conn = load_sample()
elif source == "Upload CSV file(s)":
    files = st.sidebar.file_uploader("CSV files", type="csv", accept_multiple_files=True)
    if files:
        conn = connect_from_dataframes({f.name: pd.read_csv(f) for f in files})
else:
    up = st.sidebar.file_uploader("SQLite file", type=["db", "sqlite", "sqlite3"])
    if up:
        Path("uploaded.db").write_bytes(up.getvalue())
        conn = connect_sqlite_readonly("uploaded.db")

if conn is None:
    st.info("👈 Choose a data source to begin.")
    st.stop()

schema = get_schema(conn)
with st.expander("📚 Database schema (what the AI sees)"):
    st.code(schema, language="text")

# ---------------- Chat ----------------
if "messages" not in st.session_state:
    st.session_state.messages = []   # rendered chat
    st.session_state.history = []    # (question, sql) for follow-ups


def auto_chart(df: pd.DataFrame):
    """Pick a simple chart: 1 label column + numeric column(s)."""
    if len(df) < 2 or df.shape[1] < 2:
        return
    num_cols = df.select_dtypes("number").columns.tolist()
    label = df.columns[0]
    if label in num_cols or not num_cols:
        return
    data = df.set_index(label)[num_cols[:3]]
    looks_like_time = any(k in label.lower() for k in ("date", "month", "year", "week", "day"))
    (st.line_chart if looks_like_time else st.bar_chart)(data)


def render(msg):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if "sql" in msg:
            with st.expander("🔍 SQL used"):
                st.code(msg["sql"], language="sql")
        if "df" in msg:
            st.dataframe(msg["df"], use_container_width=True)
            auto_chart(msg["df"])
            st.download_button("⬇️ Download CSV", msg["df"].to_csv(index=False),
                               "result.csv", key=f"dl{id(msg)}")


for m in st.session_state.messages:
    render(m)

question = st.chat_input("e.g. Which city has the highest revenue? Show monthly sales trend.")
if question:
    user_msg = {"role": "user", "content": question}
    st.session_state.messages.append(user_msg)
    render(user_msg)

    if not api_key:
        st.error("Add your API key in the sidebar first.")
        st.stop()

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            llm = LLMClient(provider, api_key, model)
            try:
                res = answer_question(question, conn, schema, st.session_state.history, llm.generate_sql)
                text = None
                if res.df is not None:
                    text = llm.explain(question, res.sql, res.df) if len(res.df) else "The query ran but returned no rows."
            except Exception as e:  # API / network errors
                res, text = None, f"⚠️ LLM error: {e}"

    if res is None:
        msg = {"role": "assistant", "content": text}
    elif res.df is None:
        msg = {"role": "assistant", "content": f"😕 {res.error}"}
    else:
        if res.attempts:
            text += f"\n\n*(Self-corrected after {len(res.attempts)} failed attempt(s).)*"
        msg = {"role": "assistant", "content": text, "sql": res.sql, "df": res.df}
        st.session_state.history.append((question, res.sql))
    st.session_state.messages.append(msg)
    render(msg)
