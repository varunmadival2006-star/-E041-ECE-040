# ECE-040 – Hearing-Aid Battery Life Prediction and Service Reminder Engine — Sample Data Pack

Prepared by 10 SECONDS for Team E041.

## Files

| File | What it holds | Row count |
|---|---|---|
| `patients.csv` | Patients of the clinic | 60 |
| `devices.csv` | Hearing-aid devices | 76 |
| `usage_logs.csv` | Daily usage hours per device | 6396 |
| `battery_changes.csv` | Battery change events with batch codes | 300 |
| `commands.txt` | Commands to process, in file order (comment lines start with #) | 6 commands |

## Column reference

Conventions: dates `YYYY-MM-DD`; timestamps `YYYY-MM-DD HH:MM:SS` (24h, IST, no timezone suffix); money in Rs as plain decimals (no commas, no symbol); percentages as plain numbers (12.5 = 12.5%); booleans `true`/`false`; IDs uppercase with a fixed prefix.

### patients.csv
| column | type | units / format | allowed values | notes |
|---|---|---|---|---|
| patient_id | string | `PAT-nnn` | unique | |
| name | string | | | |
| age | integer | years | | informational |
| mobile | string | 10 digits | | |

### devices.csv
| column | type | units / format | allowed values | notes |
|---|---|---|---|---|
| device_id | string | `HA-nnn` | unique | |
| patient_id | string | | from patients.csv | a patient may have two devices (L and R) |
| ear | string | | L, R | informational |
| battery_type | string | | 10, 312, 13, 675, RECHARGEABLE | rated life 80/150/220/300 h; RECHARGEABLE cell replaced every 24 months |
| purchase_date | date | YYYY-MM-DD | | anchors service schedule and 24-month warranty |
| subscription | string | | YES, NO | YES → 6-pack shipment instead of reminder |

### usage_logs.csv
| column | type | units / format | allowed values | notes |
|---|---|---|---|---|
| device_id | string | | from devices.csv | |
| log_date | date | YYYY-MM-DD | 2026-08-03 … 2026-10-31 | sorted by date; a few planted bad lines at the end |
| hours_used | decimal | hours, 1 decimal | 0–24 | > 24 must be rejected; hours on the change day count towards the new battery |

### battery_changes.csv
| column | type | units / format | allowed values | notes |
|---|---|---|---|---|
| device_id | string | | from devices.csv | no rows for RECHARGEABLE devices |
| change_date | date | YYYY-MM-DD | | the first row per device is the battery in use at the start of the log period |
| batch_code | string | | | hours achieved by a battery = sum of hours logged from its change date up to the day before the next change |

## Command file format

One command per line, `COMMAND_NAME|arg1|...`; lines starting with `#` are comments. Commands must be processed in file order.

| command | arguments | meaning |
|---|---|---|
| `LOAD_PATIENTS` / `LOAD_DEVICES` / `LOAD_USAGE` / `LOAD_CHANGES` | file | load the named file (usage lines failing validation go to the error list) |
| `RUN` | date | compute predictions, reminders, shipments, service reminders and flags as of that date using logs up to and including it; a shipment created by an earlier RUN stays open until the device's next battery change |

## Planted scenarios

Every edge case in the brief (EC1…) plus extra traps (TRAP1…). Line numbers count the header as line 1.

- **EC1** – Device with exactly 3 logged days — purchased 2026-10-29, logs on 29, 30, 31 Oct only → average of those 3 days (6.0, 8.5, 7.0) → `devices.csv` line 56 (HA-055)
- **EC2** – Battery lasting exactly 70% of rated life — size 312: first interval 90.0 h (60%, underperforms), second interval exactly 105.0 h (70%) → not underperforming, so no DEVICE_CHECK → `battery_changes.csv` lines 43, 64, 72 (HA-053)
- **EC3** – Service reminder date falling on the day of the run — purchased 2025-11-14 → cleaning and receiver-tube due 2026-11-14 → reminder date (due − 14) = 2026-10-31 run day → `devices.csv` line 61 (HA-060)
- **EC4** – Rechargeable device at exactly 24 months — RECHARGEABLE purchased 2024-10-31 → exactly 24 months on 2026-10-31: cell replacement due; warranty boundary — document whether 'within warranty' includes the 24-month day → `devices.csv` line 9 (HA-008)
- **EC5** – Batch underperforming on exactly 3 devices — batch BX2608-07 planted on 3 different devices at ~50% life → BATCH_RECALL → `battery_changes.csv` lines 76, 90, 115 (BX2608-07)
- **TRAP1** – only 2 logged days → use 10 h/day → `devices.csv` line 48 (HA-047)
- **TRAP2** – two consecutive intervals at 60% (good batches) → DEVICE_CHECK → `battery_changes.csv` lines 11, 69, 97 (HA-014)
- **TRAP3** – cleaning + receiver tube due exactly on the 2026-10-31 run date → `devices.csv` line 72 (HA-071)
- **TRAP4** – cleaning due 2026-10-01 → exactly 30 days overdue on 2026-10-31 (OVERDUE boundary) → `devices.csv` line 22 (HA-021)
- **TRAP5** – hours since change 195.0, 14-day average 10.0, size 13 → (220−195)/10 = 2.5 → 2 days → reminder; subscription YES gets a shipment (open across both runs), NO gets a reminder → `devices.csv` line 49 (HA-048); `devices.csv` line 13 (HA-012)
- **TRAP6** – batch BX2609-05 underperforms on only 2 devices → no recall → `battery_changes.csv` lines 127, 141 (BX2609-05)
- **TRAP7** – usage log of 25.0 hours → reject with an error line → `usage_logs.csv` line 6395
- **TRAP8** – usage log dated before the device purchase date → reject → `usage_logs.csv` line 6396
- **TRAP9** – duplicate usage log line (same device and date), appended out of date order at the end of the file → `usage_logs.csv` line 6397

## What is NOT in this pack

Expected outputs are not provided for this set. Validate your engine with your own test suite against the rules in your brief (BR-01 … BR-nn). A separate hidden input set with the same schema will be used at final evaluation; outputs are compared field-for-field, so follow the column formats above exactly in your own output.

## Output format expected at evaluation

**`predictions.csv`** — one row per device per RUN, sorted by device_id:
`run_date, device_id, patient_id, battery_type, last_change_date, hours_since_change, logged_days, avg_daily_hours, days_remaining, battery_action`
- avg_daily_hours to 2 decimals (10.00 when fewer than 3 days are logged); days_remaining is the floor; battery_action = NONE / REMINDER / SHIPMENT / SHIPMENT_OPEN; RECHARGEABLE devices carry blank battery columns and battery_action = CELL_DUE when 24 months have elapsed, else NONE.

**`reminders.csv`** — the ordered reminder and shipment list per RUN:
`run_date, seq, device_id, patient_id, reminder_type, due_date, status, charge`
- reminder_type = BATTERY / SHIPMENT / CLEANING / RECEIVER_TUBE / CELL_REPLACEMENT; status = DUE_SOON / DUE_TODAY / OVERDUE; charge = 0.00, 600.00 or 2500.00 per the warranty rule; sorted by due_date then device_id, seq starting at 1.

**`flags.csv`** — `run_date, flag_type, subject, detail` (flag_type = DEVICE_CHECK with device_id, BATCH_RECALL with batch_code; detail = count of underperforming intervals / devices).

**`errors.csv`** — `line_no, device_id, log_date, hours_used, reason` for rejected usage lines (reason = OVER_24H / BEFORE_PURCHASE / DUPLICATE).
