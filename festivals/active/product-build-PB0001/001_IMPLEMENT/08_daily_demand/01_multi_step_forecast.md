---
fest_type: task
fest_id: 01_multi_step_forecast.md
fest_name: multi_step_forecast
fest_parent: 08_daily_demand
fest_order: 1
fest_status: pending
fest_autonomy: medium
fest_created: 2026-12-02T20:43:46.823727+01:00
fest_tracking: true
---

# Task: multi step forecast

## Objective

Kumo forecasting with 14 steps of 1 day per product (KF0001 05/01).

## Requirements

- [ ] Pass rule written before the run
- [ ] Backtest first: write the pass rule before running, run it with the 05_proof tool on real data, record it in docs/claims.md. Nothing shows in the app without a pass.
- [ ] Same privacy rules: numbers only

## Implementation

Test first, sabotage check, browser check, then `fest task completed` and commit (CLAUDE.md, How we build).

## Done When

- [ ] All requirements met
- [ ] Per-day ranges saved for every eligible product
