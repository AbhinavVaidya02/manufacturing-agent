-- Plant POC schema (PostgreSQL). Comments double as schema descriptions for text-to-SQL.

CREATE TABLE departments (
    department_id   text PRIMARY KEY,
    department_name text NOT NULL
);

CREATE TABLE shifts (
    shift_id   text PRIMARY KEY,
    shift_name text NOT NULL,
    start_time time NOT NULL,
    end_time   time NOT NULL
);

CREATE TABLE employees (
    employee_id   text PRIMARY KEY,
    full_name     text NOT NULL,
    job_role      text NOT NULL,
    department_id text NOT NULL REFERENCES departments,
    shift_id      text NOT NULL REFERENCES shifts,
    hire_date     date NOT NULL,
    email         text NOT NULL,
    status        text NOT NULL
);

CREATE TABLE employee_private (
    employee_id        text PRIMARY KEY REFERENCES employees,
    date_of_birth      date,
    phone              text,
    monthly_salary_inr integer,
    blood_group        text
);
COMMENT ON TABLE employee_private IS 'RESTRICTED personal data. Keep off the agent table allow-list.';

CREATE TABLE skills (
    skill_id   text PRIMARY KEY,
    skill_name text NOT NULL
);

CREATE TABLE employee_skills (
    employee_id  text REFERENCES employees,
    skill_id     text REFERENCES skills,
    proficiency  text NOT NULL,
    certified_on date,
    PRIMARY KEY (employee_id, skill_id)
);

CREATE TABLE machine_models (
    model        text PRIMARY KEY,
    manufacturer text NOT NULL,
    machine_type text NOT NULL
);

CREATE TABLE machines (
    machine_id    text PRIMARY KEY,
    model         text NOT NULL REFERENCES machine_models,
    department_id text NOT NULL REFERENCES departments,
    location      text,
    serial_number text,
    installed_on  date,
    status        text NOT NULL
);
COMMENT ON COLUMN machines.machine_id IS 'Shop-floor ID such as CNC-02; also used in RCA reports';
COMMENT ON COLUMN machines.model IS 'Links to manuals and setup guides';

CREATE TABLE error_codes (
    model      text REFERENCES machine_models,
    error_code text,
    severity   text NOT NULL CHECK (severity IN ('info', 'warning', 'critical')),
    title      text NOT NULL,
    PRIMARY KEY (model, error_code)
);

CREATE TABLE sensors (
    sensor_id       text PRIMARY KEY,
    machine_id      text NOT NULL REFERENCES machines,
    sensor_type     text NOT NULL,
    unit            text NOT NULL,
    warning_limit   numeric,
    alarm_limit     numeric,
    limit_direction text NOT NULL CHECK (limit_direction IN ('high', 'low'))
);
COMMENT ON COLUMN sensors.limit_direction IS 'high: trips when value is above the limit; low: trips when below';

CREATE TABLE sensor_readings (
    sensor_id   text REFERENCES sensors,
    recorded_at timestamp,
    value       numeric NOT NULL,
    PRIMARY KEY (sensor_id, recorded_at)
);
COMMENT ON TABLE sensor_readings IS 'Hourly readings for the last 90 days. Gaps mean the machine was stopped.';

CREATE TABLE alarms (
    alarm_id   integer PRIMARY KEY,
    machine_id text NOT NULL REFERENCES machines,
    model      text NOT NULL,
    error_code text NOT NULL,
    severity   text NOT NULL,
    raised_at  timestamp NOT NULL,
    cleared_at timestamp,
    FOREIGN KEY (model, error_code) REFERENCES error_codes
);
COMMENT ON COLUMN alarms.cleared_at IS 'NULL means the alarm is still active';

CREATE TABLE work_orders (
    work_order_id  text PRIMARY KEY,
    machine_id     text NOT NULL REFERENCES machines,
    order_type     text NOT NULL CHECK (order_type IN ('corrective', 'preventive')),
    opened_at      timestamp NOT NULL,
    closed_at      timestamp,
    technician_id  text REFERENCES employees,
    problem        text NOT NULL,
    action_taken   text,
    parts_used     text,
    downtime_hours numeric,
    rca_id         text,
    status         text NOT NULL
);
COMMENT ON COLUMN work_orders.rca_id IS 'Document ID of the RCA report, if one was written';

CREATE TABLE pm_schedules (
    schedule_id   integer PRIMARY KEY,
    machine_id    text NOT NULL REFERENCES machines,
    task          text NOT NULL,
    interval_days integer NOT NULL,
    last_done_on  date,
    next_due_on   date
);
COMMENT ON COLUMN pm_schedules.next_due_on IS 'Overdue when earlier than the current date';
