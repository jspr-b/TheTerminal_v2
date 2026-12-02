---
fest_working_dir: .
fest_type: sequence
fest_id: 15_daily_demand
fest_name: daily_demand
fest_parent: 001_IMPLEMENT
fest_order: 15
fest_status: pending
fest_created: 2026-12-02T20:43:46.776422+01:00
fest_tracking: true
---

# Sequence Goal: daily_demand

**Goal:** Kumo predicts each of the next 14 days per product (not only the 14-day total), so stock can be shown day by day and the globe gets a day 0-14 slider.

## Deliverables

- Per-day ranges per product
- Stock-per-day curve
- Day 0-14 timeline on Command

## Depends on

05_proof (backtest tool), 06_auto_refresh (nightly runs). From KF0001 seq 05 and 11/01.
