---
fest_type: task
fest_id: 04_summary_speed.md
fest_name: summary_speed
fest_parent: 01_real_data_demo
fest_order: 4
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-01T16:25:09.859649+01:00
fest_updated: 2026-12-01T18:01:42.079916+01:00
fest_tracking: true
---


# Task: summary speed

## Objective

GET /command/summary answers in under 2 s on 1M order lines.

## Requirements

- [x] Measure the slow query (EXPLAIN), index or rewrite
- [x] Timing check on the UCI shop

## Done When

- [x] All requirements met