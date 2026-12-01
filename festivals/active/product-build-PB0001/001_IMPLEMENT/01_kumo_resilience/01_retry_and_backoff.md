---
fest_type: task
fest_id: 01_retry_and_backoff.md
fest_name: retry_and_backoff
fest_parent: 01_kumo_resilience
fest_order: 1
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-01T14:48:56.348405+01:00
fest_tracking: true
---

# Task: retry and backoff

## Objective

Retry hosted Kumo calls with backoff on 429/5xx and timeouts; after the last try the run fails and forecasts go stale (no fallback model).

## Requirements

- [x] Tests for 429, 503 and timeout with a fake transport
- [x] Respects Retry-After
- [x] Sabotage check: removing the retry makes a test fail

## Done When

- [x] All requirements met
