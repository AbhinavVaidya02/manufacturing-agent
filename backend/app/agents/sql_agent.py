"""SQL Agent: gets facts from PostgreSQL.

Two ways of working:
  * A specific machine is being troubleshot: run a few fixed queries. No LLM is
    needed, so it is fast, predictable and saves your API quota.
  * Any other data question: the LLM writes a SELECT, we check it, then run it.
    If it fails, the LLM gets the error and tries again (at most 2 repairs).
"""
import json
import re

from app import config, database, llm, safety
from app.state import State, send

MAX_REPAIRS = 2
SYSTEM = f"""You write one PostgreSQL SELECT query that answers the question.
Reply with the SQL only, no explanation. Use clear column names. For a chart, put the label
(name or date) in the first column and the number in the second.
{database.SCHEMA}"""

NOW = f"TIMESTAMP '{config.DATA_NOW}'"
MACHINE_QUERIES = {
    "Latest sensor readings and limits": f"""
        SELECT s.sensor_type, s.unit, round(avg(r.value), 2) AS last_24h_average,
               s.warning_limit, s.alarm_limit, s.limit_direction
        FROM sensors s JOIN sensor_readings r USING (sensor_id)
        WHERE s.machine_id = %(id)s AND r.recorded_at > {NOW} - interval '24 hours'
        GROUP BY s.sensor_type, s.unit, s.warning_limit, s.alarm_limit, s.limit_direction""",
    "Alarms in the last 14 days": f"""
        SELECT a.error_code, e.title, a.severity, count(*) AS times, max(a.raised_at) AS last_raised
        FROM alarms a JOIN error_codes e USING (model, error_code)
        WHERE a.machine_id = %(id)s AND a.raised_at > {NOW} - interval '14 days'
        GROUP BY a.error_code, e.title, a.severity ORDER BY times DESC""",
    "Repair history": """
        SELECT work_order_id, opened_at, problem, action_taken, rca_id, status
        FROM work_orders WHERE machine_id = %(id)s AND order_type = 'corrective'
        ORDER BY opened_at DESC LIMIT 8""",
    "Overdue maintenance": f"""
        SELECT task, last_done_on, next_due_on FROM pm_schedules
        WHERE machine_id = %(id)s AND next_due_on < {NOW}::date""",
}
TREND_QUERY = f"""
    SELECT s.sensor_type, s.unit, s.warning_limit, r.recorded_at::date AS day, round(avg(r.value), 2)
    FROM sensors s JOIN sensor_readings r USING (sensor_id)
    WHERE s.machine_id = %(id)s AND r.recorded_at > {NOW} - interval '14 days'
    GROUP BY s.sensor_type, s.unit, s.warning_limit, day ORDER BY s.sensor_type, day"""


def as_evidence(number: int, title: str, columns: list, rows: list) -> dict:
    records = [dict(zip(columns, row)) for row in rows]
    content = json.dumps(records, default=str) if records else "No rows found."
    return {"id": f"DB{number}", "type": "database", "title": title, "content": content}


def show_table(title: str, columns: list, rows: list, sql: str):
    send("table", title=title, columns=columns, rows=rows, sql=" ".join(sql.split()))


def machine_report(machine_id: str) -> list[dict]:
    evidence = []
    for title, sql in MACHINE_QUERIES.items():
        columns, rows = database.run_query(sql, {"id": machine_id})
        evidence.append(as_evidence(len(evidence) + 1, f"{machine_id}: {title}", columns, rows))
        show_table(f"{machine_id}: {title}", columns, rows, sql)

    # Daily averages for the charts: one chart per sensor, as their units differ.
    charts = {}
    _, rows = database.run_query(TREND_QUERY, {"id": machine_id}, max_rows=200)
    for sensor, unit, limit, day, value in rows:
        chart = charts.setdefault(sensor, {"title": f"{machine_id} {sensor.replace('_', ' ')}",
                                           "unit": unit, "limit": limit, "points": []})
        chart["points"].append({"x": day, "y": value})
    for chart in charts.values():
        send("chart", **chart)
    return evidence


def write_and_run(question: str) -> list[dict]:
    prompt = f"Question: {question}"
    for attempt in range(MAX_REPAIRS + 1):
        sql = re.sub(r"^```(?:sql)?|```$", "", llm.ask(prompt, SYSTEM)).strip()
        try:
            safe_sql = safety.check_sql(sql)
            columns, rows = database.run_query(safe_sql)
        except Exception as error:
            send("step", agent="SQL Agent", text="Fixing the query")
            prompt = f"Question: {question}\nYour query:\n{sql}\nIt failed with: {str(error)[:300]}\nWrite a corrected query."
            continue
        show_table("Query result", columns, rows, safe_sql)
        item = as_evidence(1, "Database query result", columns, rows)
        item["content"] = f"Query: {safe_sql}\nRows: {item['content']}"
        return [item]
    return [{"id": "DB1", "type": "database", "title": "Database query", "content": "The data could not be fetched."}]


def sql_agent(state: State) -> dict:
    send("step", agent="SQL Agent", text="Reading the plant database")
    if state["intent"] == "both" and state.get("machine_id"):
        evidence = machine_report(state["machine_id"])
    else:
        evidence = write_and_run(state["search_query"])
    return {"evidence": evidence}
