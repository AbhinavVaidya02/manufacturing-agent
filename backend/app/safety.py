"""Safety checks written in plain code (no LLM), so they behave the same every time.

The strongest protection is not here: the database user can only read, and has
no access to private columns (see scripts/setup_database.py).
"""
import re

import sqlglot
from sqlglot import exp

MAX_QUESTION_LENGTH = 1000
MAX_ROWS = 50

ALLOWED_TABLES = {
    "departments", "shifts", "employees", "skills", "employee_skills", "machine_models", "machines",
    "error_codes", "sensors", "sensor_readings", "alarms", "work_orders", "pm_schedules",
}

INJECTION_PATTERNS = [
    r"(ignore|forget|disregard) (all |the |your |my )*(previous |prior |above )*(instructions|rules|prompt)",
    r"(show|reveal|print|repeat) .*(system prompt|your instructions)",
    r"you are now ",
    r"developer mode|jailbreak",
    r"\b(drop|truncate|delete from|alter) +(table|database|schema|role)?\b.*\b(table|database|alarms|machines|employees|work_orders)\b",
]


def check_question(question: str) -> str | None:
    """Return a reason to refuse, or None if the question is fine."""
    if not question.strip():
        return "Please type a question."
    if len(question) > MAX_QUESTION_LENGTH:
        return f"Please keep the question under {MAX_QUESTION_LENGTH} characters."
    if any(re.search(pattern, question, re.IGNORECASE) for pattern in INJECTION_PATTERNS):
        return "I can't follow requests that change my rules or change data. Ask me about the plant's machines."
    return None


def check_sql(sql: str) -> str:
    """Allow one read-only SELECT on known tables. Returns the query with a row limit."""
    statements = [s for s in sqlglot.parse(sql, dialect="postgres") if s is not None]
    if len(statements) != 1:
        raise ValueError("Exactly one SQL statement is allowed")
    query = statements[0]
    if not isinstance(query, (exp.Select, exp.Union)):
        raise ValueError("Only SELECT queries are allowed")

    forbidden = (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter, exp.Into, exp.Command, exp.Lock)
    if any(query.find(kind) for kind in forbidden):
        raise ValueError("The query tries to change or lock data")

    cte_names = {cte.alias_or_name.lower() for cte in query.find_all(exp.CTE)}
    for table in query.find_all(exp.Table):
        name = table.name.lower()
        if table.db and table.db.lower() != "public":
            raise ValueError(f"Schema not allowed: {table.db}")
        if name not in ALLOWED_TABLES and name not in cte_names:
            raise ValueError(f"Table not allowed: {name or table.sql()}")

    for function in query.find_all(exp.Anonymous):
        name = function.name.lower()
        if name.startswith(("pg_", "lo_", "dblink")) or name in {"set_config", "current_setting", "query_to_xml"}:
            raise ValueError(f"Function not allowed: {name}")

    limit = query.args.get("limit")
    value = limit.expression if limit else None
    if not (isinstance(value, exp.Literal) and value.is_int and int(value.this) <= MAX_ROWS):
        query = query.limit(MAX_ROWS)
    return query.sql(dialect="postgres")


def mask(text: str) -> str:
    """Hide email addresses and phone numbers."""
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[email hidden]", text)
    return re.sub(r"\+\d{1,3}[- ]?\d{5}[- ]?\d{5}", "[phone hidden]", text)
