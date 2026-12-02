---
fest_type: gate
fest_id: 04_testing.md
fest_name: Testing and Verification
fest_parent: 02_kumo_resilience
fest_order: 4
fest_status: completed
fest_autonomy: medium
fest_gate_id: testing
fest_gate_type: testing
fest_managed: true
fest_created: 2026-12-01T14:49:13.92264+01:00
fest_updated: 2026-12-02T20:17:33.168006+01:00
fest_tracking: true
fest_version: "1.0"
---


# Gate: Testing and Verification

Verify all functionality implemented in this sequence works correctly.

## Test Categories

### Unit Tests

- [x] All unit tests pass
- [x] New/modified code has test coverage
- [x] Tests are meaningful (not just coverage padding)

### Integration Tests

- [x] Integration tests pass
- [x] Components work together correctly

### Error Handling

- [x] Invalid inputs are rejected gracefully
- [x] Error messages are clear and actionable
- [x] Recovery paths work correctly

## Verification

- [x] Build completes without warnings
- [x] No regressions introduced
- [ ] Coverage meets project requirements (open: the project sets no coverage target)
## Findings (2026-12-02)

- Full backend suite: 482 passed, 2 skipped (terminal, `sh tests/run_on_plain_postgres.sh`). `tsc --noEmit` clean;
  `next build` in a scratch copy (dev env unset): exit 0, no warnings.
- Sabotage, each run on tests/test_kumo.py + tests/test_forecasts.py (baseline all pass):
  | Sabotage | Tests failing |
  |---|---|
  | S1 no retry when Kumo is busy (429/5xx) | 8 |
  | S2 Retry-After ignored | 2 |
  | S3 no cap on a long Retry-After | 1 |
  | S4 call budget removed | 1 |
  | S5 shop-membership check removed (another shop's forecasts) | 1 |
- Recovery path: after the last try the error propagates, the run fails and forecasts go stale
  (test_kumo_gives_up_after_the_last_try_so_the_run_goes_stale). Real run 2026-12-02: 2,686 predictions, 17 calls, 0 retries needed.
- Live API probes (127.0.0.1:8000, POST /merchants/{id}/forecasts): bad id -> 422 naming `merchant_id`; no token -> 401
  "Login required"; another shop -> 403 "No access to this merchant"; shop without the owner's OK -> 409 with a plain reason.
- Not checked: coverage percentage (no target set).