-- Run from this folder:  psql -d <database> -v ON_ERROR_STOP=1 -f load.sql
\encoding UTF8
\i schema.sql
\copy departments      FROM 'csv/departments.csv'      CSV HEADER
\copy shifts           FROM 'csv/shifts.csv'           CSV HEADER
\copy employees        FROM 'csv/employees.csv'        CSV HEADER
\copy employee_private FROM 'csv/employee_private.csv' CSV HEADER
\copy skills           FROM 'csv/skills.csv'           CSV HEADER
\copy employee_skills  FROM 'csv/employee_skills.csv'  CSV HEADER
\copy machine_models   FROM 'csv/machine_models.csv'   CSV HEADER
\copy machines         FROM 'csv/machines.csv'         CSV HEADER
\copy error_codes      FROM 'csv/error_codes.csv'      CSV HEADER
\copy sensors          FROM 'csv/sensors.csv'          CSV HEADER
\copy sensor_readings  FROM 'csv/sensor_readings.csv'  CSV HEADER
\copy alarms           FROM 'csv/alarms.csv'           CSV HEADER
\copy work_orders      FROM 'csv/work_orders.csv'      CSV HEADER
\copy pm_schedules     FROM 'csv/pm_schedules.csv'     CSV HEADER
