"""Reading from PostgreSQL.

There is one database login (from .env). Before running a query we switch to the
role "agent_ro", which can only read and cannot see private columns.
"""
from datetime import date, datetime, time
from decimal import Decimal

import psycopg

from app import config

# What the SQL Agent is told about the database.
SCHEMA = f"""
Tables (PostgreSQL):
departments(department_id, department_name)
shifts(shift_id, shift_name, start_time, end_time)
employees(employee_id, job_role, department_id, shift_id, hire_date, status)   -- names are private
skills(skill_id, skill_name)
employee_skills(employee_id, skill_id, proficiency, certified_on)
machine_models(model, manufacturer, machine_type)
machines(machine_id, model, department_id, location, serial_number, installed_on, status)
error_codes(model, error_code, severity, title)          -- severity: info, warning, critical
sensors(sensor_id, machine_id, sensor_type, unit, warning_limit, alarm_limit, limit_direction)  -- limit_direction: high, low
sensor_readings(sensor_id, recorded_at, value)           -- hourly, last 90 days
alarms(alarm_id, machine_id, model, error_code, severity, raised_at, cleared_at)  -- cleared_at NULL = still active
work_orders(work_order_id, machine_id, order_type, opened_at, closed_at, technician_id, problem, action_taken, parts_used, downtime_hours, rca_id, status)
  -- order_type: corrective, preventive; status: open, closed
pm_schedules(schedule_id, machine_id, task, interval_days, last_done_on, next_due_on)

Values: machine_id looks like CNC-02, CMP-01, IMM-03, PMP-01, CNV-02.
sensor_type: spindle_temperature, spindle_vibration, coolant_pressure, axis_motor_load, discharge_temperature,
discharge_pressure, motor_current, hydraulic_oil_temperature, barrel_zone2_temperature, injection_pressure,
bearing_vibration, bearing_temperature, gearbox_temperature, belt_speed.

The current date and time is TIMESTAMP '{config.DATA_NOW}'. Use this value, never now() or CURRENT_DATE.
"""


def to_json_value(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    if isinstance(value, (date, time)):
        return value.isoformat()
    return value


def run_query(sql: str, params: dict | None = None, max_rows: int = 50) -> tuple[list[str], list[list]]:
    """Return (column names, rows)."""
    with psycopg.connect(**config.db_connect_args(), connect_timeout=10) as connection:
        connection.read_only = True
        with connection.cursor() as cursor:
            cursor.execute("SET ROLE agent_ro")           # drop to limited permissions
            cursor.execute("SET statement_timeout = '5s'")
            cursor.execute(sql, params)
            columns = [column.name for column in cursor.description]
            rows = [[to_json_value(v) for v in row] for row in cursor.fetchmany(max_rows)]
    return columns, rows


def machine_model(machine_id: str) -> str | None:
    _, rows = run_query("SELECT model FROM machines WHERE machine_id = %(id)s", {"id": machine_id})
    return rows[0][0] if rows else None
