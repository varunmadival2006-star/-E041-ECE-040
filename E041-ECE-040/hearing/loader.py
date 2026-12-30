"""CSV loading and validation. Hours are kept as integer tenths to stay exact."""
import csv
from datetime import date

RATED_HOURS = {"10": 80, "312": 150, "13": 220, "675": 300}


def _rows(path):
    with open(path, newline="", encoding="utf-8-sig") as handle:
        yield from enumerate(csv.DictReader(handle), 2)  # header is line 1


def patients(path):
    return {r["patient_id"]: r for _, r in _rows(path)}


def devices(path, known_patients):
    result = {}
    for line, r in _rows(path):
        kind = r["battery_type"]
        if (r["device_id"] in result or r["patient_id"] not in known_patients
                or kind not in (*RATED_HOURS, "RECHARGEABLE")
                or r["subscription"] not in ("YES", "NO")):
            raise ValueError(f"invalid device on line {line}")
        r["purchase_date"] = date.fromisoformat(r["purchase_date"])
        result[r["device_id"]] = r
    return result


def usage(path, known_devices):
    """Return ({device: {date: tenths}}, rejected rows)."""
    logs, errors = {d: {} for d in known_devices}, []
    for line, r in _rows(path):
        device, reason = r["device_id"], None
        try:
            day, hours = date.fromisoformat(r["log_date"]), float(r["hours_used"])
        except ValueError:
            reason = "BAD_FORMAT"
        if reason is None:
            if device not in known_devices:
                reason = "UNKNOWN_DEVICE"
            elif hours > 24:
                reason = "OVER_24H"
            elif not hours >= 0:
                reason = "BAD_FORMAT"
            elif day < known_devices[device]["purchase_date"]:
                reason = "BEFORE_PURCHASE"
            elif day in logs[device]:
                reason = "DUPLICATE"
        if reason:
            errors.append([line, device, r["log_date"], r["hours_used"], reason])
        else:
            logs[device][day] = round(hours * 10)
    return logs, errors


def changes(path, known_devices):
    """Return {device: [(date, batch), ...]} in date order."""
    result = {d: [] for d in known_devices}
    for line, r in _rows(path):
        if r["device_id"] not in known_devices:
            raise ValueError(f"unknown device on line {line}")
        result[r["device_id"]].append((date.fromisoformat(r["change_date"]), r["batch_code"]))
    for history in result.values():
        history.sort()
    return result
