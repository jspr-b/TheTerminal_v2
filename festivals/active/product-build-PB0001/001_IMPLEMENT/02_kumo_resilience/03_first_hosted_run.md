---
fest_type: task
fest_id: 03_first_hosted_run.md
fest_name: first_hosted_run
fest_parent: 02_kumo_resilience
fest_order: 3
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-01T14:48:56.349503+01:00
fest_updated: 2026-12-01T21:17:41.048833+01:00
fest_tracking: true
---




# Task: first hosted run

## Objective

OWNER-BLOCKED (key): first real hosted Relational run end to end and the #7 Tabular retest.

## Requirements

- [x] NVIDIA_API_KEY in backend_v2/.env
- [x] Run recorded in experiments/ with the pass rule written first

## Findings

PASSED 3/3, see experiments/kumo_hosted_uci/RESULT.md (320/320 answered, 85% inside range, 41% lower miss than the simple guess). Two NVIDIA API changes fixed test-first.

## Done When

- [x] All requirements met