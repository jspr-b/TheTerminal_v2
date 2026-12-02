---
fest_type: task
fest_id: 03_first_forecast_auto.md
fest_name: first_forecast_auto
fest_parent: 03_onboarding
fest_order: 3
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-02T16:16:29.541925+01:00
fest_updated: 2026-12-02T16:32:22.666097+01:00
fest_tracking: true
---


# Task: First Kumo forecast without another click

## Objective

With the box ticked, Kumo runs right after the import and the 14-day ranges appear in the welcome panel; without it, nothing goes to NVIDIA.

## Requirements

- [x] Kumo only with the owner's OK, also for the manual run button (409 otherwise) - test first, failed before the fix
- [x] "Turn on" in the panel for shops that said no
- [x] Honest states: waiting for sales, Kumo busy, Kumo failed

## Findings

- Hosted Kumo on the UCI shop through the app: 2,686 products, 17 calls, 54 MB, 27 s; predictions saved, Products cards now show ranges.
- Ranges are wide right now (the dates map to mid-December 2011, the run-up to the shop's Christmas close).

## Done When

- [x] 482 backend tests pass; sabotage: Kumo without OK and claiming someone else's connection both caught