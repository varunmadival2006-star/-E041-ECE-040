"""One RUN: predictions, reminders, shipments and flags as of a date."""
from collections import defaultdict
from datetime import timedelta

from . import rules
from .loader import RATED_HOURS


class Engine:
    def __init__(self, devices, logs, changes):
        self.devices, self.logs, self.changes = devices, logs, changes
        self.shipments = {}  # device -> run date it was created

    def run(self, run):
        predictions, reminders, weak_devices = [], [], {}
        weak_batches = defaultdict(set)
        for key, device in sorted(self.devices.items()):
            purchase = device["purchase_date"]
            if purchase > run:
                continue

            def remind(kind, due, state, amount=0):
                reminders.append((due, key, kind, state, amount))

            logs = {d: h for d, h in self.logs.get(key, {}).items() if d <= run}
            history = [c for c in self.changes.get(key, []) if c[0] <= run]
            head = [run, key, device["patient_id"], device["battery_type"]]

            if device["battery_type"] == "RECHARGEABLE":
                due = rules.add_months(purchase, 24)
                while rules.add_months(due, 24) <= run:
                    due = rules.add_months(due, 24)
                action = "NONE"
                if run >= due:
                    action = "CELL_DUE"
                    remind("CELL_REPLACEMENT", due, rules.status(due, run),
                           rules.charge(purchase, due, 600))
                predictions.append(head + ["", "", "", "", "", action])
            else:
                rated = RATED_HOURS[device["battery_type"]]
                since = history[-1][0] if history else purchase
                used = sum(h for d, h in logs.items() if d >= since)
                recent = [logs[d] for d in sorted(logs)[-14:]]
                days = rules.days_remaining(rated, used, recent)
                average = sum(recent) / len(recent) / 10 if len(recent) >= 3 else 10
                action = self.battery_action(device, days, since, run)
                if action in ("REMINDER", "SHIPMENT"):
                    wait = max(days, 0)
                    remind("BATTERY" if action == "REMINDER" else "SHIPMENT",
                           run + timedelta(days=wait),
                           "DUE_SOON" if wait else "DUE_TODAY")
                predictions.append(head + [since if history else "", f"{used / 10:.1f}",
                                           len(recent), f"{average:.2f}",
                                           "" if days is None else days, action])

                weak = []
                for (start, batch), (end, _) in zip(history, history[1:]):
                    achieved = sum(h for d, h in logs.items() if start <= d < end)
                    weak.append(rules.underperforms(achieved, rated))
                    if weak[-1]:
                        weak_batches[batch].add(key)
                if any(a and b for a, b in zip(weak, weak[1:])):
                    weak_devices[key] = sum(weak)

            for kind, months, amount in rules.SERVICES:
                due = rules.latest_cycle(purchase, months, run)
                if due:
                    remind(kind, due, rules.status(due, run),
                           rules.charge(purchase, due, amount))

        ordered = [[run, seq, key, self.devices[key]["patient_id"], kind, due, state,
                    f"{amount:.2f}"]
                   for seq, (due, key, kind, state, amount) in enumerate(sorted(reminders), 1)]
        flags = [[run, "BATCH_RECALL", batch, len(found)]
                 for batch, found in sorted(weak_batches.items()) if len(found) >= 3]
        flags += [[run, "DEVICE_CHECK", key, n] for key, n in sorted(weak_devices.items())]
        return predictions, ordered, flags

    def battery_action(self, device, days, last_change, run):
        key = device["device_id"]
        if key in self.shipments:
            if last_change > self.shipments[key]:  # battery changed: shipment closed
                del self.shipments[key]
            else:
                return "SHIPMENT_OPEN"
        if days is None or days > 2:
            return "NONE"
        if device["subscription"] == "NO":
            return "REMINDER"
        self.shipments[key] = run
        return "SHIPMENT"
