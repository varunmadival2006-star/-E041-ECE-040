"""Usage: python main.py [data/commands.txt] [output_dir]"""
import csv
import sys
from datetime import date
from pathlib import Path

from hearing import loader
from hearing.engine import Engine

HEADERS = {
    "predictions": "run_date device_id patient_id battery_type last_change_date "
                   "hours_since_change logged_days avg_daily_hours days_remaining battery_action",
    "reminders": "run_date seq device_id patient_id reminder_type due_date status charge",
    "flags": "run_date flag_type subject detail",
    "errors": "line_no device_id log_date hours_used reason",
}


def write(out, name, rows):
    out.mkdir(parents=True, exist_ok=True)
    with open(out / f"{name}.csv", "w", newline="", encoding="utf-8") as handle:
        csv.writer(handle, lineterminator="\n").writerows([HEADERS[name].split()] + rows)


def run(command_file, out_dir):
    base, out = Path(command_file).parent, Path(out_dir)
    patients, devices, logs, changes, errors, engine = {}, {}, {}, {}, [], None
    results = {"predictions": [], "reminders": [], "flags": []}
    with open(command_file, encoding="utf-8-sig") as handle:
        for number, line in enumerate(handle, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            name, *args = line.split("|")
            try:
                if name == "LOAD_PATIENTS":
                    patients = loader.patients(base / args[0])
                elif name == "LOAD_DEVICES":
                    devices = loader.devices(base / args[0], patients)
                elif name == "LOAD_USAGE":
                    logs, errors = loader.usage(base / args[0], devices)
                    write(out, "errors", errors)
                    for row in errors:
                        print(f"REJECTED usage line {row[0]}: {row[1]} {row[4]}")
                elif name == "LOAD_CHANGES":
                    changes = loader.changes(base / args[0], devices)
                elif name == "RUN":
                    if not devices:
                        raise ValueError("load patients and devices first")
                    engine = engine or Engine(devices, logs, changes)
                    day = date.fromisoformat(args[0])
                    for key, rows in zip(results, engine.run(day)):
                        results[key] += rows
                        write(out, key, results[key])
                    dashboard(day, results)
                else:
                    raise ValueError(f"unknown command {name}")
            except (ValueError, KeyError, IndexError, OSError) as error:
                raise SystemExit(f"ERROR line {number}: {error}")
    return results


def dashboard(day, results):
    print(f"\n=== Clinic dashboard {day} ===\nUpcoming actions:")
    for r in results["reminders"]:
        if r[0] == day:
            print(f"  {r[1]:>3}. {r[5]} {r[2]} {r[3]} {r[4]:<16} {r[6]:<9} Rs {r[7]}")
    print("Flags:")
    for r in results["flags"]:
        if r[0] == day:
            print(f"  {r[1]} {r[2]} ({r[3]})")


if __name__ == "__main__":
    args = sys.argv[1:]
    run(args[0] if args else "data/commands.txt", args[1] if len(args) > 1 else "output")
