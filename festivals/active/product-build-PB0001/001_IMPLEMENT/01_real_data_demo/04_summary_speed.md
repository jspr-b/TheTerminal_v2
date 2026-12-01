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

## Findings

- Measured first: the endpoint answered in 0.5-0.8 s on the UCI shop. The 'minutes' in 02 were caused by the 175 MB pairs request hogging the database (fixed by 03).
- EXPLAIN: the per-day units query scanned all 1,014,945 lines (1.4 s). Rewritten to read the 28-day window only. Commit 9e35a62.
- Test with 300k old lines: 0.06 s new vs 0.25 s old; sabotage with the old query fails.
- Also found: tests read the owner's real NVIDIA key from .env. conftest now empties it.

## Done When

- [x] All requirements met