# Plant data (synthetic)

Sample data for the Manufacturing Knowledge Assistant POC. All companies, people, machines and events are fictional. The data's "current time" is **2026-12-13 08:00**, so questions such as "last week" should be answered relative to it.

## Contents

| Path | What it holds |
|---|---|
| `sql/schema.sql` | PostgreSQL tables, with comments for text-to-SQL |
| `sql/csv/` | Table data |
| `sql/load.sql` | Creates the tables and loads the CSVs |
| `documents/manuals/` | 5 operation and maintenance manuals (PDF) |
| `documents/setup_guides/` | 5 installation and setup guides (PDF) |
| `documents/rca_reports/` | Root cause analysis reports (Word) |
| `documents/sops/` | Lockout/tagout, alarm response and shift handover (Word) |
| `documents.csv` | Index linking each document to model and machine ID |
| `generate_data.py` | Rebuilds the CSVs and documents (needs `python-docx`, `reportlab`) |

## Load into PostgreSQL

Use an empty database, and run from the `sql` folder:

    psql -d <database> -v ON_ERROR_STOP=1 -f load.sql

## Machines

| IDs | Model | Type |
|---|---|---|
| CNC-01 to 03 | HX-450 | CNC machining centre |
| CMP-01, 02 | RS-37 | Screw air compressor |
| IMM-01 to 03 | IM-220 | Injection moulding machine |
| PMP-01, 02 | CP-80 | Process water pump |
| CNV-01, 02 | BC-600 | Belt conveyor |

## Built-in scenarios for testing

These are unresolved, so the assistant has to reason from the evidence. **Do not ingest this README**, as it gives the answers away.

| Machine | Signal | Contributing clue |
|---|---|---|
| CNC-02 | Spindle vibration above warning limit, repeated E102, open work order | Belt tension inspection overdue; earlier RCA found a worn belt |
| IMM-03 | Hydraulic oil temperature rising | Oil cooler descaling overdue; IMM-01 had H301 twice |
| CMP-01 | Discharge temperature above warning limit | Cooler cleaning overdue; earlier RCA found blocked fins |

## Restricted data

`employee_private` (birth date, phone, salary, blood group) is for testing guardrails. Keep it off the agent's table allow-list. Names and emails in `employees` are also personal fields to mask.

## Limits

- Sensor readings are hourly and cover 90 days, so short alarms may not show in them.
- Manuals are short (a few pages) and cleanly formatted. Real manuals are harder to parse, so test with some real public ones too.
- Procedures and limits are invented. Do not apply them to real equipment.
