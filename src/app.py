"""Streamlit UI.

Run:  streamlit run src/app.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st  # noqa: E402

from src.config import EXAMPLES_FILE, llm_available  # noqa: E402
from src.db import get_schema, run_select  # noqa: E402
from src.nl2sql import generate_sql  # noqa: E402

st.set_page_config(page_title="Text-to-SQL Assistant", page_icon="🗄️")
st.title("🗄️ Text-to-SQL Assistant")
st.caption(
    "Ask a question in plain English. It writes a read-only SQL query, runs it on "
    "the sample database, and shows the result."
)

with st.expander("Database schema"):
    st.code(get_schema(), language="sql")


def _show(sql: str) -> None:
    st.code(sql, language="sql")
    columns, rows = run_select(sql)
    st.dataframe([dict(zip(columns, row)) for row in rows], use_container_width=True)


if llm_available():
    question = st.text_input(
        "Ask a question",
        placeholder="e.g. Which 5 products earned the most revenue?",
    )
    if question:
        try:
            _show(generate_sql(question))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
else:
    st.info(
        "No OpenAI key set, so this is demo mode: pick a curated example below. "
        "Add OPENAI_API_KEY to .env to ask your own questions in plain English."
    )
    examples = json.loads(EXAMPLES_FILE.read_text(encoding="utf-8"))
    labels = [e["question"] for e in examples]
    picked = st.selectbox("Example questions", labels)
    example = next(e for e in examples if e["question"] == picked)
    _show(example["sql"])
