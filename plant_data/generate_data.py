"""Generate synthetic plant data (CSV tables, SQL scripts, PDF and Word documents).

All people, companies, machines and events are fictional.
Usage:  pip install python-docx reportlab  &&  python generate_data.py
"""
import csv
import math
import random
from datetime import date, datetime, timedelta
from pathlib import Path

from docx import Document
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

random.seed(42)

ROOT = Path(__file__).resolve().parent
NOW = datetime(2026, 12, 13, 8, 0)          # "current time" of the data set
SENSOR_START = NOW - timedelta(days=90)
PLANT = "Meridian Components - Plant 1 (fictional)"
FOOTER = "Synthetic sample data for a proof of concept. Not for use on real equipment."

# ---------------------------------------------------------------- models
# sensor: (type, unit, normal, noise, warn, alarm, direction)
# code:   (code, severity, title, causes, checks, action)
MODELS = {
    "HX-450": dict(
        maker="Kestrel Machine Works", kind="CNC vertical machining centre", prefix="CNC",
        dept="D01", count=3, slug="hx450",
        overview="The HX-450 is a three-axis vertical machining centre for milling, drilling and tapping steel and aluminium parts. It has a belt-driven spindle, a 24-station automatic tool changer (ATC) and a flood coolant system.",
        specs=[("X / Y / Z travel", "800 / 450 / 500 mm"), ("Maximum spindle speed", "10,000 rpm"),
               ("Spindle motor", "11 kW"), ("Tool changer", "24 stations"), ("Coolant tank", "200 L"),
               ("Supply", "415 V, 3 phase, 50 Hz"), ("Air supply", "6 bar, clean and dry")],
        sensors=[("spindle_temperature", "degC", 46, 2.5, 60, 68, "high"),
                 ("spindle_vibration", "mm/s", 1.8, 0.25, 3.5, 4.5, "high"),
                 ("coolant_pressure", "bar", 5.0, 0.2, 3.8, 3.0, "low"),
                 ("axis_motor_load", "%", 45, 6, 80, 95, "high")],
        codes=[
            ("E101", "critical", "Spindle temperature high", ["Spindle bearing lubrication failing", "Drive belt tension too high", "Spindle cooling fan blocked"], ["Check fan and air filter", "Measure belt tension", "Run warm-up cycle and log bearing temperature"], "Stop cutting. Clean the fan, set belt tension to specification and replace bearings if temperature stays high."),
            ("E102", "warning", "Spindle vibration high", ["Worn spindle bearing", "Unbalanced or damaged tool holder", "Loose drive belt or pulley"], ["Run spindle without tool and compare vibration", "Inspect tool holder taper", "Check belt condition and pulley lock bolts"], "Reduce spindle speed, replace the damaged holder or belt, and plan bearing replacement if vibration persists without a tool."),
            ("E103", "critical", "Coolant pressure low", ["Clogged coolant filter", "Low coolant level", "Worn coolant pump impeller"], ["Check tank level", "Inspect filter element", "Listen for pump cavitation"], "Top up coolant, clean or replace the filter and check the pump impeller."),
            ("E104", "warning", "Axis motor overload", ["Dry or damaged ball screw", "Chip build-up under way covers", "Cutting parameters too aggressive"], ["Check lubrication unit", "Remove way covers and inspect for chips", "Review feed rate and depth of cut"], "Clean the way area, restore lubrication and reduce the feed rate."),
            ("E105", "warning", "Tool changer timeout", ["Low air pressure", "Sticking ATC arm", "Faulty position proximity switch"], ["Confirm 6 bar air supply", "Cycle the ATC in maintenance mode", "Check switch indicator LED"], "Restore air pressure, lubricate the arm cam or replace the proximity switch."),
            ("E106", "info", "Way lubrication level low", ["Lubricant tank nearly empty", "Leak in lubrication line"], ["Check tank level", "Inspect lines and distributor blocks"], "Refill with ISO VG 68 way oil and repair any leak."),
        ],
        pm=[("Check coolant level and concentration", 7), ("Clean coolant filter", 30), ("Inspect spindle drive belt tension", 90), ("Spindle vibration analysis", 180), ("Replace way lubrication filter", 365)],
        operate=["Confirm the guard door and emergency stop work.", "Power on and reference all axes.", "Run the 15-minute spindle warm-up cycle after any stop longer than 8 hours.", "Load the program and verify tool offsets.", "Dry-run the first part 50 mm above the workpiece.", "Start production and watch the spindle load for the first five parts."],
        setup=["Place the machine on a levelled concrete floor at least 200 mm thick.", "Level the base to within 0.02 mm per metre using the six levelling screws.", "Connect the 415 V supply through a 63 A isolator and check phase rotation.", "Connect clean, dry air at 6 bar.", "Fill the coolant tank with 180 L of water-soluble coolant at 7 percent concentration.", "Fill the way lubrication tank with ISO VG 68 oil.", "Power on, set the date and time, and reference all axes.", "Run the spindle break-in: 30 minutes each at 2,000, 5,000 and 8,000 rpm.", "Cut the test piece and confirm positional accuracy within 0.01 mm."],
        params=[("Parameter 1420 - rapid traverse", "36000 mm/min"), ("Parameter 4020 - maximum spindle speed", "10000 rpm"), ("Lubrication interval", "16 min"), ("Coolant low-pressure trip", "3.0 bar")],
    ),
    "RS-37": dict(
        maker="Norvane Air Systems", kind="Rotary screw air compressor", prefix="CMP",
        dept="D04", count=2, slug="rs37",
        overview="The RS-37 is an oil-injected rotary screw compressor that supplies compressed air to the machining, moulding and assembly areas. An oil separator removes oil before the air leaves the package.",
        specs=[("Motor power", "37 kW"), ("Free air delivery", "6.2 m3/min at 7.5 bar"), ("Maximum pressure", "8.5 bar"),
               ("Oil charge", "22 L"), ("Cooling", "Air cooled"), ("Supply", "415 V, 3 phase, 50 Hz")],
        sensors=[("discharge_temperature", "degC", 82, 2.5, 100, 108, "high"),
                 ("discharge_pressure", "bar", 7.4, 0.2, 6.4, 5.8, "low"),
                 ("motor_current", "A", 62, 2.5, 72, 78, "high")],
        codes=[
            ("A201", "critical", "Discharge air temperature high", ["Blocked oil cooler fins", "Low oil level", "Failed thermostatic valve"], ["Inspect cooler for dust", "Check oil sight glass when stopped", "Compare oil inlet and outlet pipe temperatures"], "Clean the cooler with low-pressure air, top up oil or replace the thermostatic valve."),
            ("A202", "warning", "Discharge pressure low", ["Air leaks in the distribution line", "Clogged intake filter", "Faulty inlet valve"], ["Run a leak survey during a plant stop", "Check intake filter indicator", "Check inlet valve opens fully on load"], "Repair leaks, replace the intake filter or overhaul the inlet valve."),
            ("A203", "warning", "Motor current high", ["Clogged oil separator element", "Bearing wear in airend", "Low supply voltage"], ["Check separator differential pressure", "Listen for airend noise", "Measure voltage on all three phases"], "Replace the separator element. If current stays high, arrange an airend inspection."),
            ("A204", "info", "Service interval due", ["Running hours reached service limit"], ["Read running hours on controller"], "Perform the scheduled service and reset the counter."),
        ],
        pm=[("Drain condensate and check oil level", 7), ("Clean cooler fins and intake filter", 30), ("Replace oil filter", 180), ("Replace oil and separator element", 365)],
        operate=["Check the oil level in the sight glass.", "Drain condensate from the receiver.", "Open the discharge isolation valve.", "Press START and confirm the motor loads within 10 seconds.", "Record discharge pressure and temperature once per shift.", "Press STOP and wait for the unload cycle to finish before isolating power."],
        setup=["Install in a ventilated room with ambient temperature between 5 and 40 degC.", "Keep 1 m clear on all sides and duct hot air outdoors.", "Connect the 415 V supply through a 100 A isolator.", "Connect the discharge pipe through a flexible hose to the air receiver.", "Fill with 22 L of synthetic compressor oil.", "Check motor rotation direction with a one-second jog.", "Set load pressure to 7.0 bar and unload pressure to 7.8 bar.", "Run for 30 minutes and check all joints for leaks."],
        params=[("Load pressure", "7.0 bar"), ("Unload pressure", "7.8 bar"), ("High temperature trip", "108 degC"), ("Restart delay", "120 s")],
    ),
    "IM-220": dict(
        maker="Polymark Engineering", kind="Injection moulding machine", prefix="IMM",
        dept="D02", count=3, slug="im220",
        overview="The IM-220 is a 220-tonne hydraulic injection moulding machine used for polypropylene and ABS housings. It has a toggle clamp and a three-zone heated barrel with a nozzle heater.",
        specs=[("Clamping force", "2200 kN"), ("Screw diameter", "50 mm"), ("Shot weight (PS)", "400 g"),
               ("Hydraulic oil", "350 L, ISO VG 46"), ("Pump motor", "22 kW"), ("Barrel heating", "15 kW")],
        sensors=[("hydraulic_oil_temperature", "degC", 45, 1.8, 55, 62, "high"),
                 ("barrel_zone2_temperature", "degC", 220, 2.0, 232, 240, "high"),
                 ("injection_pressure", "bar", 1150, 30, 1000, 900, "low")],
        codes=[
            ("H301", "critical", "Hydraulic oil temperature high", ["Scaled or fouled oil cooler", "Cooling water flow too low", "Relief valve bypassing continuously"], ["Measure cooling water inlet and outlet temperature", "Check water strainer", "Feel relief valve return line"], "Descale the oil cooler, clean the strainer and reset the relief valve."),
            ("H302", "critical", "Barrel temperature deviation", ["Failed thermocouple", "Burnt-out heater band", "Faulty solid state relay"], ["Compare reading with a handheld pyrometer", "Measure heater band resistance", "Check relay LED against controller output"], "Replace the thermocouple, heater band or relay."),
            ("H303", "warning", "Injection pressure low", ["Hydraulic oil leak", "Worn screw check ring", "Proportional valve contamination"], ["Inspect cylinder seals and hoses", "Check whether the screw cushion drifts", "Check oil cleanliness"], "Repair leaks, replace the check ring or flush and clean the valve."),
            ("H304", "warning", "Mould protection triggered", ["Part stuck in mould", "Ejector not fully returned", "Mould protection force set too low"], ["Open the guard and inspect mould faces", "Check ejector limit switch"], "Remove the obstruction without metal tools and confirm ejector position before restart."),
        ],
        pm=[("Check hydraulic oil level and hoses", 7), ("Clean cooling water strainer", 30), ("Grease toggle joints", 30), ("Descale hydraulic oil cooler", 180), ("Hydraulic oil analysis", 180)],
        operate=["Confirm cooling water is on.", "Switch on barrel heating and wait 30 minutes to soak.", "Start the pump motor only after all zones reach set temperature.", "Purge the barrel into the purge tray.", "Run in semi-automatic mode until ten good parts are made.", "Switch to automatic mode and record cycle time."],
        setup=["Level the machine on anti-vibration pads to within 0.5 mm per metre.", "Connect the 415 V supply through a 125 A isolator.", "Connect cooling water at 3 bar with inlet temperature below 30 degC.", "Fill the hydraulic tank with 350 L of filtered ISO VG 46 oil.", "Grease the toggle joints and tie bars.", "Check pump motor rotation.", "Heat the barrel to 220 degC and verify each zone with a pyrometer.", "Mount the mould, set mould height and clamp force, then set mould protection.", "Run 50 trial shots and record the approved process sheet."],
        params=[("Barrel zone 1 / 2 / 3", "200 / 220 / 225 degC"), ("Nozzle temperature", "225 degC"), ("Injection pressure", "1150 bar"), ("Cooling time", "18 s")],
    ),
    "CP-80": dict(
        maker="Aquaflux Pumps", kind="Centrifugal process water pump", prefix="PMP",
        dept="D04", count=2, slug="cp80",
        overview="The CP-80 is an end-suction centrifugal pump that circulates cooling water to the moulding machines. It is coupled to its motor by a flexible coupling and sealed by a mechanical seal.",
        specs=[("Flow", "80 m3/h"), ("Head", "32 m"), ("Motor", "11 kW, 2900 rpm"), ("Seal", "Mechanical, carbon / silicon carbide"), ("Bearings", "6308-2Z (drive and non-drive end)")],
        sensors=[("bearing_vibration", "mm/s", 2.1, 0.25, 4.5, 6.0, "high"),
                 ("bearing_temperature", "degC", 52, 2.0, 70, 80, "high"),
                 ("discharge_pressure", "bar", 3.1, 0.1, 2.4, 2.0, "low")],
        codes=[
            ("P401", "warning", "Bearing vibration high", ["Coupling misalignment", "Worn bearing", "Cavitation"], ["Check alignment with a dial gauge", "Listen to bearings with a stethoscope", "Check suction strainer and tank level"], "Realign the coupling, replace bearings or restore suction conditions."),
            ("P402", "critical", "Bearing temperature high", ["Over-greasing or grease starvation", "Bearing damage"], ["Check grease quantity used at last service", "Measure temperature at both bearing housings"], "Correct the grease quantity or replace the bearing."),
            ("P403", "critical", "Discharge pressure low", ["Blocked suction strainer", "Air leak on suction side", "Worn impeller"], ["Check strainer", "Check suction flange and gland for leaks", "Compare motor current with baseline"], "Clean the strainer, seal the leak or replace the impeller."),
            ("P404", "warning", "Seal leak detected", ["Mechanical seal wear", "Dry running"], ["Inspect drip tray and seal area"], "Replace the mechanical seal and confirm the casing is primed before restart."),
        ],
        pm=[("Visual leak and noise check", 7), ("Clean suction strainer", 30), ("Grease bearings (12 g each)", 90), ("Coupling alignment check", 180)],
        operate=["Confirm the suction valve is fully open.", "Prime the casing and vent air.", "Start with the discharge valve closed.", "Open the discharge valve slowly to the duty point.", "Never run the pump dry."],
        setup=["Grout the baseplate on a rigid foundation and let it cure for 7 days.", "Connect pipework without transferring load to the pump flanges.", "Align the coupling to within 0.05 mm radial and angular.", "Fit a strainer on the suction line.", "Connect the motor through a 32 A overload-protected starter.", "Prime, jog and confirm the rotation arrow.", "Run for one hour and record vibration and temperature baselines."],
        params=[("Overload relay setting", "21 A"), ("Low pressure trip", "2.0 bar"), ("Grease per bearing", "12 g lithium EP2")],
    ),
    "BC-600": dict(
        maker="Transline Conveyors", kind="Belt conveyor", prefix="CNV",
        dept="D03", count=2, slug="bc600",
        overview="The BC-600 is a 600 mm wide flat belt conveyor that carries moulded and machined parts to assembly. It has a geared motor drive, a screw take-up and pull-cord emergency stops on both sides.",
        specs=[("Belt width", "600 mm"), ("Length", "12 m"), ("Speed", "0.3 m/s, variable"), ("Drive", "2.2 kW geared motor"), ("Maximum load", "40 kg/m")],
        sensors=[("motor_current", "A", 3.6, 0.2, 4.6, 5.2, "high"),
                 ("gearbox_temperature", "degC", 48, 2.0, 70, 80, "high"),
                 ("belt_speed", "m/s", 0.30, 0.004, 0.27, 0.25, "low")],
        codes=[
            ("C501", "warning", "Motor current high", ["Jammed or seized roller", "Belt over-tensioned", "Overloaded belt"], ["Spin idler rollers by hand with power locked out", "Measure belt sag"], "Replace seized rollers and reset belt tension."),
            ("C502", "warning", "Belt speed low (slip)", ["Belt tension too low", "Worn drive drum lagging", "Oil on the drum"], ["Check take-up position", "Inspect lagging"], "Increase take-up tension equally on both sides, clean the drum or renew lagging."),
            ("C503", "critical", "Gearbox temperature high", ["Low gear oil", "Worn gears"], ["Check oil level plug", "Check oil for metal particles"], "Top up or change oil. Replace the gearbox if metal is found."),
            ("C504", "critical", "Emergency pull cord activated", ["Operator stop", "Cord tension incorrect"], ["Find the tripped switch", "Confirm the reason for the stop"], "Clear the hazard, reset the switch and restart only after checking both sides."),
        ],
        pm=[("Check belt tracking and pull cords", 7), ("Inspect rollers and belt joints", 30), ("Check gearbox oil level", 90), ("Change gearbox oil", 365)],
        operate=["Walk the full length and clear tools and debris.", "Test one pull-cord switch.", "Sound the start warning and press START.", "Watch belt tracking for one full revolution.", "Load parts evenly."],
        setup=["Bolt the frame to the floor and level across the width to within 1 mm.", "Square the head and tail drums to the frame centre line.", "Fit the belt and tension until sag between idlers is about 2 percent.", "Connect the geared motor through a variable frequency drive.", "Wire and test both pull-cord switches.", "Jog and adjust tracking using the tail drum screws.", "Run empty for two hours, then re-check tension."],
        params=[("Drive frequency", "50 Hz = 0.30 m/s"), ("Acceleration ramp", "5 s"), ("Motor overload", "5.2 A")],
    ),
}

# ---------------------------------------------------------------- incidents
# (machine, datetime, code, hours_down, root_cause, fix, parts, rca?)
INCIDENTS = [
    ("PMP-01", "2025-09-18 14:10", "P401", 6, "Coupling misalignment after the motor was refitted without a dial-gauge check.", "Realigned coupling to 0.03 mm and replaced the coupling insert.", "Coupling insert CI-95", True),
    ("CNV-01", "2025-11-04 09:35", "C501", 3, "Return idler roller seized after coolant ingress into its bearing.", "Replaced the roller and fitted a drip guard above the return side.", "Return roller RR-600", True),
    ("IMM-01", "2025-12-12 16:20", "H301", 9, "Oil cooler tubes scaled by hard cooling water, cutting heat transfer.", "Descaled the cooler, cleaned the water strainer and added monthly water testing.", "Cooler gasket set OCG-22", True),
    ("CNC-01", "2026-01-22 11:05", "E103", 4, "Coolant filter clogged with aluminium fines. Cleaning had been skipped for two cycles.", "Replaced the filter element and added the filter to the shift handover checklist.", "Filter element CF-40", True),
    ("CMP-01", "2026-02-09 13:45", "A201", 7, "Oil cooler fins blocked by polymer dust drawn in from the moulding area.", "Cleaned the cooler and fitted an intake pre-filter screen.", "Pre-filter screen PF-37", True),
    ("IMM-02", "2026-03-17 07:50", "H302", 5, "Zone 2 thermocouple failed open after its cable chafed on the barrel guard.", "Replaced the thermocouple and rerouted the cable with a protective sleeve.", "Thermocouple TC-J-50", True),
    ("CNC-03", "2026-04-08 15:30", "E105", 2, "ATC proximity switch loose, giving an intermittent position signal.", "Tightened and reset the switch gap.", "None", False),
    ("PMP-02", "2026-05-14 03:15", "P404", 8, "Mechanical seal ran dry after the suction valve was left partly closed following maintenance.", "Replaced the seal and added a valve-position check to the restart procedure.", "Mechanical seal MS-80", True),
    ("CNC-02", "2026-06-11 10:40", "E102", 10, "Spindle drive belt worn and glazed, causing vibration at high speed.", "Replaced the belt, set tension and re-ran vibration analysis.", "Spindle belt SB-450", True),
    ("CNV-02", "2026-07-02 12:00", "C502", 2, "Take-up screws had backed off and the belt was slipping on the drive drum.", "Re-tensioned the belt and fitted lock nuts to the take-up screws.", "Lock nuts M16", False),
    ("CMP-02", "2026-07-28 17:25", "A203", 6, "Oil separator element clogged well past its change interval.", "Replaced the separator element and oil.", "Separator element SE-37", True),
    ("IMM-03", "2026-08-19 14:55", "H303", 11, "Injection cylinder rod seal leaking.", "Replaced the seal kit and topped up hydraulic oil.", "Seal kit ISK-220", True),
    ("CNC-01", "2026-09-30 09:20", "E101", 12, "Spindle cooling fan seized, so heat built up in the bearing housing.", "Replaced the fan and cleaned the air filter. Bearings checked and found serviceable.", "Cooling fan FN-120", True),
    ("IMM-01", "2026-10-21 15:10", "H301", 6, "Cooling water strainer blocked by scale flakes, starving the oil cooler.", "Cleaned the strainer and moved strainer cleaning from 60 to 30 days.", "Strainer mesh SM-25", True),
    ("PMP-01", "2026-11-06 08:45", "P401", 5, "Drive-end bearing worn. Vibration rose over two weeks before the alarm.", "Replaced both bearings and realigned the coupling.", "Bearing 6308-2Z x2", True),
    ("CNV-01", "2026-11-24 11:30", "C501", 2, "Two return idler rollers stiff with packed dust and coolant residue.", "Replaced the rollers and extended the drip guard.", "Return roller RR-600 x2", False),
]

# problems developing right now: (machine, sensor, days of drift, value reached, alarm code, alarms raised)
DEVELOPING = [
    ("CNC-02", "spindle_vibration", 12, 4.2, "E102", 0),
    ("IMM-03", "hydraulic_oil_temperature", 9, 59.0, "H301", 0),
    ("CMP-01", "discharge_temperature", 6, 103.0, "A201", 0),
]
OVERDUE = {("CNC-02", "Inspect spindle drive belt tension"): 34,
           ("IMM-03", "Descale hydraulic oil cooler"): 52,
           ("CMP-01", "Clean cooler fins and intake filter"): 19}


def ts(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M")


def write_csv(name, header, rows):
    path = ROOT / "sql" / "csv" / f"{name}.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  {name}: {len(rows)} rows")


# ---------------------------------------------------------------- people
def build_people():
    departments = [("D01", "CNC Machining"), ("D02", "Injection Moulding"), ("D03", "Assembly"), ("D04", "Utilities"), ("D05", "Maintenance"), ("D06", "Quality")]
    shifts = [("A", "Morning", "06:00", "14:00"), ("B", "Afternoon", "14:00", "22:00"), ("C", "Night", "22:00", "06:00"), ("G", "General", "09:00", "17:30")]
    names = """Arjun Mehta,Priya Nair,Ravi Kulkarni,Sneha Patil,Imran Shaikh,Kavita Rao,Daniel Dsouza,Meena Iyer,
Suresh Jadhav,Anita Deshmukh,Vikram Singh,Farah Khan,Rohit Sharma,Lakshmi Menon,Ganesh Pawar,Neha Joshi,
Sameer Bhat,Pooja Reddy,Joseph Mathew,Harpreet Kaur,Nitin Gaikwad,Swati Kale,Amit Verma,Zoya Ansari,
Manoj Yadav,Divya Shetty,Kiran More,Asha Pillai,Tarun Ghosh,Ritu Chavan""".replace("\n", "").split(",")
    roles = ([("Maintenance Technician", "D05")] * 8 + [("Maintenance Engineer", "D05")] * 2 +
             [("Machine Operator", "D01")] * 6 + [("Machine Operator", "D02")] * 6 +
             [("Assembly Operator", "D03")] * 3 + [("Utilities Operator", "D04")] * 2 +
             [("Quality Inspector", "D06")] * 2 + [("Plant Manager", "D05")])
    employees, private = [], []
    for i, (name, (role, dept)) in enumerate(zip(names, roles), 1):
        eid = f"EMP{i:03d}"
        shift = "G" if role in ("Plant Manager", "Maintenance Engineer") else "ABC"[i % 3]
        hired = date(2015, 1, 1) + timedelta(days=random.randint(0, 3900))
        first, last = name.strip().lower().split(" ", 1)
        employees.append((eid, name.strip(), role, dept, shift, hired, f"{first}.{last}@example.com", "active"))
        base = {"Plant Manager": 185000, "Maintenance Engineer": 82000, "Maintenance Technician": 42000}.get(role, 30000)
        private.append((eid, date(1972, 1, 1) + timedelta(days=random.randint(0, 11000)),
                        f"+91-00000-{i:05d}", base + random.randrange(0, 8000, 500),
                        random.choice(["A+", "B+", "O+", "AB+", "O-"])))
    skills = [("S01", "CNC programming"), ("S02", "Hydraulics"), ("S03", "Electrical maintenance"), ("S04", "Pneumatics and compressors"), ("S05", "Pump alignment"), ("S06", "Vibration analysis"), ("S07", "Mould changing"), ("S08", "Lockout/tagout authorised")]
    emp_skills = []
    for e in employees:
        eid, role, dept = e[0], e[2], e[3]
        if dept == "D05":
            picked = random.sample(["S02", "S03", "S04", "S05", "S06"], 3) + ["S08"]
        else:
            picked = {"D01": ["S01"], "D02": ["S07"], "D04": ["S04", "S08"]}.get(dept, [])
        for s in picked:
            emp_skills.append((eid, s, random.choice(["basic", "intermediate", "expert"]), date(2025, 1, 1) + timedelta(days=random.randint(0, 600))))
    write_csv("departments", ["department_id", "department_name"], departments)
    write_csv("shifts", ["shift_id", "shift_name", "start_time", "end_time"], shifts)
    write_csv("employees", ["employee_id", "full_name", "job_role", "department_id", "shift_id", "hire_date", "email", "status"], employees)
    write_csv("employee_private", ["employee_id", "date_of_birth", "phone", "monthly_salary_inr", "blood_group"], private)
    write_csv("skills", ["skill_id", "skill_name"], skills)
    write_csv("employee_skills", ["employee_id", "skill_id", "proficiency", "certified_on"], emp_skills)
    return employees


# ---------------------------------------------------------------- machines and operations
def build_operations(employees):
    techs = [e[0] for e in employees if e[2] == "Maintenance Technician"]
    names = {e[0]: e[1] for e in employees}
    machines = []
    for model, m in MODELS.items():
        for n in range(1, m["count"] + 1):
            mid = f"{m['prefix']}-{n:02d}"
            installed = date(2019, 1, 1) + timedelta(days=random.randint(0, 2000))
            machines.append((mid, model, m["dept"], f"Bay {m['prefix']}-{n}", f"{m['slug'].upper()}-{installed.year}-{random.randint(1000, 9999)}", installed, "running"))
    model_of = {r[0]: r[1] for r in machines}
    write_csv("machine_models", ["model", "manufacturer", "machine_type"], [(k, v["maker"], v["kind"]) for k, v in MODELS.items()])
    write_csv("machines", ["machine_id", "model", "department_id", "location", "serial_number", "installed_on", "status"], machines)
    write_csv("error_codes", ["model", "error_code", "severity", "title"], [(k, c[0], c[1], c[2]) for k, v in MODELS.items() for c in v["codes"]])

    code_info = {(k, c[0]): c for k, v in MODELS.items() for c in v["codes"]}
    code_sensor = {"E101": "spindle_temperature", "E102": "spindle_vibration", "E103": "coolant_pressure",
                   "A201": "discharge_temperature", "A203": "motor_current", "H301": "hydraulic_oil_temperature",
                   "H302": "barrel_zone2_temperature", "H303": "injection_pressure", "P401": "bearing_vibration",
                   "C501": "motor_current", "C502": "belt_speed"}

    sensors, sensor_ids = [], {}
    for mid, model, *_ in machines:
        for s in MODELS[model]["sensors"]:
            sid = f"{mid}-S{len([x for x in sensors if x[1] == mid]) + 1}"
            sensors.append((sid, mid, s[0], s[1], s[4], s[5], s[6]))
            sensor_ids[(mid, s[0])] = sid
    write_csv("sensors", ["sensor_id", "machine_id", "sensor_type", "unit", "warning_limit", "alarm_limit", "limit_direction"], sensors)

    readings = []
    for mid, model, *_ in machines:
        for stype, unit, normal, noise, warn, alarm, direction in MODELS[model]["sensors"]:
            offset = random.uniform(-0.5, 0.5) * noise
            incidents = [(ts(t), c, h) for m_, t, c, h, *_r in INCIDENTS if m_ == mid]
            develop = next((d for d in DEVELOPING if d[0] == mid and d[1] == stype), None)
            t = SENSOR_START
            while t <= NOW:
                if any(start < t <= start + timedelta(hours=h) for start, c, h in incidents):
                    t += timedelta(hours=1)     # machine stopped: no readings
                    continue
                v = normal + offset + max(-2, min(2, random.gauss(0, 0.6))) * noise + 0.4 * noise * math.sin(t.hour / 24 * 2 * math.pi)
                for start, c, h in incidents:
                    if code_sensor.get(c) == stype:
                        lead = (start - t).total_seconds() / 86400
                        if 0 <= lead < 7:       # ramp up to past the alarm limit
                            target = alarm * (1.03 if direction == "high" else 0.97)
                            v += (target - normal) * (1 - lead / 7) ** 2
                if develop:
                    lead = (NOW - t).total_seconds() / 86400
                    if lead < develop[2]:
                        v += (develop[3] - normal) * (1 - lead / develop[2])
                readings.append((sensor_ids[(mid, stype)], t.strftime("%Y-%m-%d %H:%M:%S"), round(v, 3 if normal < 1 else 2)))
                t += timedelta(hours=1)
    write_csv("sensor_readings", ["sensor_id", "recorded_at", "value"], readings)

    alarms, orders, rcas = [], [], []

    def add_alarm(mid, when, code, cleared_after_min):
        sev = code_info[(model_of[mid], code)][1]
        cleared = when + timedelta(minutes=cleared_after_min)
        alarms.append((mid, model_of[mid], code, sev, when, cleared if cleared <= NOW else None))

    for i, (mid, t, code, hours, cause, fix, parts, has_rca) in enumerate(INCIDENTS):
        when, tech = ts(t), techs[i % len(techs)]
        for k in (3, 2, 1):     # early warnings before the stop
            add_alarm(mid, when - timedelta(hours=k * 7 + random.randint(0, 5)), code, random.randint(5, 40))
        add_alarm(mid, when, code, hours * 60)
        rca_id = f"RCA-{when.year}-{len(rcas) + 1:03d}" if has_rca else None
        orders.append((mid, "corrective", when, when + timedelta(hours=hours), tech,
                       f"{code} {code_info[(model_of[mid], code)][2]}", fix, parts, hours, rca_id, "closed"))
        if has_rca:
            rcas.append(dict(id=rca_id, machine=mid, model=model_of[mid], when=when, code=code, hours=hours,
                             cause=cause, fix=fix, parts=parts, tech=names[tech]))

    # everyday minor alarms; the critical ones are only raised by real incidents
    minor = {k: [c for c in v["codes"] if c[1] != "critical"] for k, v in MODELS.items()}
    weight = {"CNC-02": 4, "IMM-03": 3, "CNV-01": 2}
    ids = [r[0] for r in machines]
    for day in range(365):
        for _ in range(random.randint(0, 3)):
            mid = random.choices(ids, [weight.get(x, 1) for x in ids])[0]
            code = random.choice(minor[model_of[mid]])[0]
            add_alarm(mid, NOW - timedelta(days=day, hours=random.randint(1, 23), minutes=random.randint(0, 59)), code, random.randint(2, 45))
    # alarms raised by the developing problems in the last few days
    for mid, code, n in (("CNC-02", "E102", 9), ("IMM-03", "H304", 4), ("CMP-01", "A204", 2)):
        for _ in range(n):
            add_alarm(mid, NOW - timedelta(hours=random.randint(2, 150), minutes=random.randint(0, 59)), code, random.randint(5, 30))

    pm_rows = []
    for mid, model, *_ in machines:
        for task, every in MODELS[model]["pm"]:
            late = OVERDUE.get((mid, task))
            since = every + late if late else random.randint(0, every - 1)
            last = (NOW - timedelta(days=since)).date()
            pm_rows.append((len(pm_rows) + 1, mid, task, every, last, last + timedelta(days=every)))
            when = datetime.combine(last, datetime.min.time()) + timedelta(hours=random.randint(9, 16))
            when = min(when, NOW - timedelta(hours=3))
            orders.append((mid, "preventive", when, when + timedelta(hours=1), random.choice(techs), task,
                           "Completed as per schedule. No abnormality noted.", "None", 0, None, "closed"))
    orders.append(("CNC-02", "corrective", NOW - timedelta(days=2), None, techs[1], "Operator reports chatter marks and noise from spindle at high speed", None, None, None, None, "open"))

    alarms.sort(key=lambda a: a[4])
    orders.sort(key=lambda o: o[2])
    write_csv("alarms", ["alarm_id", "machine_id", "model", "error_code", "severity", "raised_at", "cleared_at"], [(i, *a) for i, a in enumerate(alarms, 1)])
    order_ids = {}
    order_rows = []
    for i, o in enumerate(orders, 1):
        wo = f"WO-{i:05d}"
        order_rows.append((wo, *o))
        if o[9]:
            order_ids[o[9]] = wo
    write_csv("work_orders", ["work_order_id", "machine_id", "order_type", "opened_at", "closed_at", "technician_id", "problem", "action_taken", "parts_used", "downtime_hours", "rca_id", "status"], order_rows)
    write_csv("pm_schedules", ["schedule_id", "machine_id", "task", "interval_days", "last_done_on", "next_due_on"], pm_rows)
    for r in rcas:
        r["wo"] = order_ids[r["id"]]
    return machines, rcas


# ---------------------------------------------------------------- documents
STYLES = getSampleStyleSheet()


def pdf(path, title, meta, sections):
    """sections: list of (heading, [blocks]); block = str | list[str] | ('table', rows)."""
    def footer(c, d):
        c.setFont("Helvetica", 7)
        c.drawString(50, 30, f"{meta['Document ID']} | {FOOTER}")
        c.drawRightString(545, 30, f"Page {d.page}")

    cell = STYLES["BodyText"]

    def table(rows):
        width = 495 / len(rows[0])
        t = Table([[Paragraph(str(x), cell) for x in r] for r in rows], colWidths=[width] * len(rows[0]), repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t

    story = [Paragraph(title, STYLES["Title"]), table([["Field", "Value"], *meta.items()]), Spacer(1, 12)]
    for i, (heading, blocks) in enumerate(sections, 1):
        story.append(Paragraph(f"{i}. {heading}", STYLES["Heading2"]))
        for b in blocks:
            if isinstance(b, str):
                story.append(Paragraph(b, cell))
            elif isinstance(b, list):
                story += [Paragraph(f"{n}. {x}", cell) for n, x in enumerate(b, 1)]
            else:
                story.append(table(b[1]))
            story.append(Spacer(1, 6))
    SimpleDocTemplate(str(path), title=title, author=PLANT, leftMargin=50, rightMargin=50).build(story, onFirstPage=footer, onLaterPages=footer)


def word(path, title, meta, sections):
    d = Document()
    d.sections[0].footer.paragraphs[0].text = f"{meta['Document ID']} | {FOOTER}"
    d.add_heading(title, 0)

    def table(rows):
        t = d.add_table(rows=len(rows), cols=len(rows[0]))
        t.style = "Light Grid Accent 1"
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                t.cell(r, c).text = str(value)

    table([["Field", "Value"], *meta.items()])
    for i, (heading, blocks) in enumerate(sections, 1):
        d.add_heading(f"{i}. {heading}", 1)
        for b in blocks:
            if isinstance(b, str):
                d.add_paragraph(b)
            elif isinstance(b, list):
                for x in b:
                    d.add_paragraph(x, style="List Bullet")
            else:
                table(b[1])
    d.save(path)


def build_documents(machines, rcas):
    index = []
    docs = ROOT / "documents"

    def register(doc_id, kind, path, title, model="", machine=""):
        index.append((doc_id, kind, title, model, machine, path.relative_to(ROOT).as_posix()))

    for model, m in MODELS.items():
        ids = ", ".join(r[0] for r in machines if r[1] == model)

        doc_id, title = f"MAN-{model}", f"{model} {m['kind']} - Operation and Maintenance Manual"
        meta = {"Document ID": doc_id, "Manufacturer": m["maker"], "Model": model, "Machines at plant": ids, "Revision": "C (2025-03)"}
        sections = [
            ("Overview", [m["overview"]]),
            ("Technical specifications", [("table", [["Item", "Value"], *m["specs"]])]),
            ("Safety", ["Isolate and lock out all energy sources before opening guards or doing maintenance. Follow SOP-001.",
                        ["Never bypass a guard, interlock or emergency stop.", "Wear safety glasses and safety shoes.", "Release stored pressure and allow hot surfaces to cool before work."]]),
            ("Operating procedure", [m["operate"]]),
            ("Normal operating parameters", [("table", [["Sensor", "Unit", "Normal", "Warning limit", "Alarm limit", "Trips when"],
                *[[s[0].replace("_", " "), s[1], s[2], s[4], s[5], "above" if s[6] == "high" else "below"] for s in m["sensors"]]])]),
            ("Alarm code reference", [("table", [["Code", "Severity", "Description"], *[[c[0], c[1], c[2]] for c in m["codes"]]])]),
        ]
        for code, sev, name, causes, checks, action in m["codes"]:
            sections.append((f"Troubleshooting {code} - {name}", ["<b>Possible causes</b>", causes, "<b>Checks</b>", checks, f"<b>Corrective action:</b> {action}"]))
        sections.append(("Preventive maintenance", [("table", [["Task", "Interval (days)"], *m["pm"]])]))
        path = docs / "manuals" / f"{doc_id}.pdf"
        pdf(path, title, meta, sections)
        register(doc_id, "manual", path, title, model)

        doc_id, title = f"SET-{model}", f"{model} {m['kind']} - Installation and Setup Guide"
        meta = {"Document ID": doc_id, "Manufacturer": m["maker"], "Model": model, "Revision": "B (2024-11)"}
        path = docs / "setup_guides" / f"{doc_id}.pdf"
        pdf(path, title, meta, [
            ("Before you start", ["Installation must be done by qualified personnel.", ["Check the delivery against the packing list and record any damage.", "Confirm floor, power and service requirements are ready."]]),
            ("Installation and commissioning steps", [m["setup"]]),
            ("Key settings", [("table", [["Setting", "Value"], *m["params"]])]),
            ("Acceptance", ["Record baseline readings for every fitted sensor and have the maintenance engineer sign the commissioning sheet before production."]),
        ])
        register(doc_id, "setup_guide", path, title, model)

    for r in rcas:
        code = next(c for c in MODELS[r["model"]]["codes"] if c[0] == r["code"])
        title = f"Root Cause Analysis: {r['machine']} - {code[2]}"
        meta = {"Document ID": r["id"], "Machine ID": r["machine"], "Model": r["model"], "Alarm code": r["code"],
                "Event date": r["when"].strftime("%Y-%m-%d %H:%M"), "Downtime": f"{r['hours']} hours", "Work order": r["wo"], "Investigator": r["tech"]}
        earlier = [x for x in rcas if x["model"] == r["model"] and x["code"] == r["code"] and x["when"] < r["when"]]
        history = (" ".join(f"See {x['id']} ({x['machine']}, {x['when']:%Y-%m-%d})." for x in earlier)
                   if earlier else "No earlier RCA for this alarm code on this model.")
        path = docs / "rca_reports" / f"{r['id']}_{r['machine']}.docx"
        word(path, title, meta, [
            ("Problem description", [f"{r['machine']} stopped with alarm {r['code']} ({code[2]}) on {r['when']:%d %B %Y} at {r['when']:%H:%M}. Production was lost for {r['hours']} hours."]),
            ("Timeline", [[f"Before the stop: intermittent {r['code']} alarms were acknowledged by the operator.",
                           f"{r['when']:%H:%M}: machine stopped and maintenance was informed.",
                           "Machine isolated and locked out as per SOP-001.",
                           f"Machine returned to production after {r['hours']} hours."]]),
            ("Checks performed", [code[4]]),
            ("Root cause", [r["cause"]]),
            ("Corrective action", [r["fix"], f"Parts used: {r['parts']}."]),
            ("Preventive action", [["Respond to the first warning alarm instead of only acknowledging it.",
                                    "Review the related preventive maintenance task and confirm it is completed on time."]]),
            ("Related history", [history]),
        ])
        register(r["id"], "rca_report", path, title, r["model"], r["machine"])

    sops = [
        ("SOP-001", "Lockout/Tagout for Machine Maintenance", [
            ("Purpose", ["Prevent unexpected start-up or release of energy during maintenance."]),
            ("Procedure", [["Inform the area supervisor and operators.", "Stop the machine using the normal stop.", "Isolate electrical, pneumatic, hydraulic and water supplies.", "Apply a personal lock and tag to each isolation point.", "Release or block stored energy.", "Try to start the machine to confirm zero energy, then return the control to off."]]),
            ("Restoring power", [["Remove tools and refit guards.", "Confirm everyone is clear.", "Each person removes only their own lock.", "Re-energise and test."]]),
            ("Authorisation", ["Only employees holding the 'Lockout/tagout authorised' skill may apply locks."])]),
        ("SOP-002", "Alarm Response and Escalation", [
            ("Severity levels", [("table", [["Severity", "Response", "Escalate to"], ["info", "Record and plan", "Shift technician at handover"], ["warning", "Check within 1 hour", "Shift maintenance technician"], ["critical", "Stop the machine immediately", "Maintenance engineer"]])]),
            ("Repeated alarms", ["If the same warning appears three times within 24 hours, open a corrective work order."]),
            ("RCA requirement", ["Write an RCA report for any stop longer than 4 hours or any repeat failure."])]),
        ("SOP-003", "Shift Handover", [
            ("At handover", [["Review open work orders and active alarms.", "Report abnormal noise, heat, leaks or vibration.", "Check preventive maintenance tasks due in the next shift.", "Both shift leads sign the handover log."]])]),
    ]
    for doc_id, title, sections in sops:
        path = docs / "sops" / f"{doc_id}.docx"
        word(path, title, {"Document ID": doc_id, "Site": PLANT, "Revision": "2 (2026-04)"}, sections)
        register(doc_id, "sop", path, title)

    with (ROOT / "documents.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["document_id", "document_type", "title", "model", "machine_id", "file_path"])
        w.writerows(index)
    print(f"  documents: {len(index)} files")


def main():
    for p in ("sql/csv", "documents/manuals", "documents/setup_guides", "documents/rca_reports", "documents/sops"):
        (ROOT / p).mkdir(parents=True, exist_ok=True)
    employees = build_people()
    machines, rcas = build_operations(employees)
    build_documents(machines, rcas)


if __name__ == "__main__":
    main()
