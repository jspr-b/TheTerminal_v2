---
fest_type: task
fest_id: 02_call_budget.md
fest_name: call_budget
fest_parent: 03_kumo_resilience
fest_order: 2
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-01T14:48:56.348835+01:00
fest_updated: 2026-12-01T15:15:05.434219+01:00
fest_tracking: true
---


# Task: call budget

## Objective

Cap Kumo calls per store per run and log calls, rows and seconds so cost per store is known.

## Requirements

- [x] Budget setting with a test
- [x] One log line per run with calls, items and duration, never row contents

## Findings

- Built in 4347eed: call budget per run, best sellers first; calls and payload bytes recorded per run, never row contents.
- tests/test_forecasts.py: test_run_stops_at_the_call_budget_and_forecasts_best_sellers_first, test_run_records_calls_and_payload_size.
  Re-run 2026-12-01: 31 passed. Re-recorded in fest after the milestone reorder reset its progress record.

## Done When

- [x] All requirements met