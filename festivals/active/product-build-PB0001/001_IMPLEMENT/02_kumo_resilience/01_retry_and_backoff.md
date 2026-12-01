---
fest_type: task
fest_id: 01_retry_and_backoff.md
fest_name: retry_and_backoff
fest_parent: 02_kumo_resilience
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

## Findings

- Built in a64a822, ticked in 325c29b (before the milestone reorder, which reset fest's progress record; re-recorded 2026-12-01).
- Kumo client retries 429/5xx/timeouts up to 4 tries with backoff, follows Retry-After capped at 60 s; permanent errors fail fast.
- tests/test_kumo.py (10 tests); the original sabotage run made 8 fail. Re-run 2026-12-01: test_kumo + test_forecasts 31 passed.

## Done When

- [x] All requirements met
