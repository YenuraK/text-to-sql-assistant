"""Natural language to SQL, using an LLM with the database schema as context.

Only used when an OpenAI key is configured. Without a key, the app falls back to
the curated example queries in examples/ (see cli.py / app.py).
"""
from src.config import CHAT_MODEL
from src.db import get_schema

SYSTEM = """You are an expert data analyst. Convert the user's question into a single
SQLite query that answers it.

Rules:
- Output ONLY the SQL. No markdown fences, no commentary.
- Use only the tables and columns in the schema below.
- The query must be read-only: a single SELECT (or WITH ... SELECT) statement.

Schema:
{schema}"""


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if "\n" in text:
            first, rest = text.split("\n", 1)
            if first.strip().lower() in {"sql", ""}:
                text = rest
    return text.strip().rstrip(";").strip()


def generate_sql(question: str) -> str:
    from langchain_openai import ChatOpenAI
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_core.output_parsers import StrOutputParser

    prompt = ChatPromptTemplate.from_messages(
        [("system", SYSTEM), ("human", "{question}")]
    )
    llm = ChatOpenAI(model=CHAT_MODEL, temperature=0)
    chain = prompt | llm | StrOutputParser()
    raw = chain.invoke({"schema": get_schema(), "question": question})
    return _strip_fences(raw)
