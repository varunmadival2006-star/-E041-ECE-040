# E041 ECE-040 Hearing-Aid Battery and Service Engine - Design

## Flow
commands.txt -> loader (validate) -> engine (one RUN per date) -> CSV files and dashboard

## Modules
- hearing/loader.py: reads and validates input
- hearing/rules.py: business rules as pure functions
- hearing/engine.py: predictions, reminders, shipments, flags
- main.py: commands and output

## Entities
Patient (1) - Device (1 or 2); Device (1) - UsageLog and BatteryChange (many)

## Business rules
- BR-01 Life: 10 = 80 h, 312 = 150 h, 13 = 220 h, 675 = 300 h; rechargeable cell every 24 months.
- BR-02 Prediction: floor((life - used since change) / average of last 14 logged days);
  10 h/day when fewer than 3 days are logged.
- BR-03 Reminder at 2 days or fewer; subscribers get a shipment, one open per device.
- BR-04 Below 70% of life twice in a row = DEVICE_CHECK; batch weak on 3+ devices = BATCH_RECALL.
- BR-05 Cleaning every 6 months, tube every 12; remind 14 days before, overdue at 30 days.
- BR-06 Warranty 24 months: free inside; after it tube Rs 2500, other service Rs 600.
- BR-07 Reject usage over 24 h, before purchase, or duplicated.

## Rolling 14-day average
One unusually long or short day is only 1/14 of the average, so the predicted date does not
jump. The trade-off is that a real change in habit takes up to 14 logged days to show fully.

## Assumptions
- The 24-month day is inside warranty, judged on the service due date.
- No service records exist, so the latest due cycle is treated as still open.
- Status DUE_TODAY covers day 0 to day 29 after the due date.
- Receiver tube is priced as the receiver replacement.
- The reminder list shows a shipment only in the run that creates it.
