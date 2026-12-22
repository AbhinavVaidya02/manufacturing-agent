"""Create the plant database, load the CSV files and set the agent's permissions.

    python -m scripts.setup_database            first time
    python -m scripts.setup_database --reset    delete the plant tables and load again
"""
import sys

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from app import config, safety

# Order matters: a table must be loaded after the tables it refers to.
TABLES = ["departments", "shifts", "employees", "employee_private", "skills", "employee_skills", "machine_models",
          "machines", "error_codes", "sensors", "sensor_readings", "alarms", "work_orders", "pm_schedules"]


def create_database_if_missing():
    """Local PostgreSQL: create the database named in DATABASE_URL if it is missing.
    On a hosted database (Neon) it already exists, so any failure here is ignored."""
    settings = conninfo_to_dict(config.DATABASE_URL)
    name = settings.get("dbname")
    try:
        # "postgres" is the database every server has, so we connect there to create ours.
        with psycopg.connect(make_conninfo(config.DATABASE_URL, dbname="postgres"), autocommit=True,
                             connect_timeout=10) as connection:
            if not connection.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone():
                connection.execute(sql.SQL("CREATE DATABASE {} ENCODING 'UTF8' TEMPLATE template0").format(sql.Identifier(name)))
                print(f"Created database {name}")
    except psycopg.Error:
        pass


def main():
    create_database_if_missing()
    folder = config.DATA_DIR / "sql"
    with psycopg.connect(**config.db_connect_args()) as connection:     # one transaction: all or nothing
        exists = connection.execute("SELECT to_regclass('public.machines')").fetchone()[0]
        if exists and "--reset" not in sys.argv:
            sys.exit("Tables already exist. Run again with --reset to delete and reload them.")
        for table in reversed(TABLES):
            connection.execute(sql.SQL("DROP TABLE IF EXISTS {}").format(sql.Identifier(table)))
        connection.execute((folder / "schema.sql").read_text(encoding="utf-8"))

        for table in TABLES:
            command = sql.SQL("COPY {} FROM STDIN WITH (FORMAT csv, HEADER true)").format(sql.Identifier(table))
            with connection.cursor().copy(command) as copy:
                copy.write((folder / "csv" / f"{table}.csv").read_bytes())
            print(f"Loaded {table}")

        # A permission set, not a second login: it has no password and cannot sign in.
        # The agent switches to it before each query (see app/database.py).
        if not connection.execute("SELECT 1 FROM pg_roles WHERE rolname = 'agent_ro'").fetchone():
            connection.execute("CREATE ROLE agent_ro")
        connection.execute("ALTER ROLE agent_ro NOLOGIN")
        connection.execute("GRANT agent_ro TO CURRENT_USER")
        connection.execute("GRANT USAGE ON SCHEMA public TO agent_ro")
        for table in sorted(safety.ALLOWED_TABLES - {"employees"}):
            connection.execute(sql.SQL("GRANT SELECT ON {} TO agent_ro").format(sql.Identifier(table)))
        connection.execute("GRANT SELECT (employee_id, job_role, department_id, shift_id, hire_date, status) "
                           "ON employees TO agent_ro")
    print("Database is ready.")


if __name__ == "__main__":
    main()
