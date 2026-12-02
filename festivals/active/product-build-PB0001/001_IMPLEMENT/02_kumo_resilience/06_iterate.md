---
fest_type: gate
fest_id: 06_iterate.md
fest_name: Review Results and Iterate
fest_parent: 02_kumo_resilience
fest_order: 6
fest_status: completed
fest_autonomy: medium
fest_gate_id: iterate
fest_gate_type: iterate
fest_managed: true
fest_created: 2026-12-01T14:49:13.92457+01:00
fest_updated: 2026-12-02T20:25:50.493544+01:00
fest_tracking: true
fest_version: "1.0"
---


# Gate: Review Results and Iterate

Address all findings from testing and code review. Iterate until the sequence meets quality standards.

## Findings to Address

### From Testing

- [x] Testing gate found no failures (482 pass, 5 sabotages caught). Coverage target: none set, left open there.

### From Code Review

- [x] R1 budget-cut products keep their last range, marked stale (carry_forward_predictions, is_stale); track record skips the copies
- [x] R2 cancel or a save error marks the run failed (except BaseException + shield; save inside the try)
- [x] R3 whole run has a deadline (RUN_DEADLINE_S = 600, asyncio.timeout)
- [x] R4 onboarding run uses kumo_max_calls_per_run
- [x] R5 cost log counts HTTP tries (KumoClient.attempts_made) and the compact UTF-8 bytes really sent
- [x] R6 kumo_max_calls_per_run must be 1-500
- [x] R-S1 docstring corrected; R-S6 leak invariant tested; R-S7 backtest privacy check no longer an assert
- [ ] R-S2 retry connection errors / 408 + jitter: open, belongs to 06/01 scheduler (nightly runs) where retries of whole runs are planned
- [ ] R-S3 keep paid batches when a later one fails: open, needs a 'partial' run status (schema change), 06/01
- [ ] R-S4 group order lines once per run: open, speed only (17 calls took 27 s on 4,707 products)
- [ ] R-S5 refuse a second run while one runs: open, 06/01 (the scheduler owns when runs start)

## Iteration

For each finding:

1. Fix the issue
2. Re-run affected tests
3. Verify linting passes

## Definition of Done

- [x] All critical findings fixed (there were none; all 6 should-fix fixed)
- [x] All tests pass after changes (494 passed, 2 skipped)
- [ ] Linting passes (open: no lint config yet, 09/01 CI)
- [x] Code review findings addressed
- [x] Ready to commit
## Findings (2026-12-02)

Each fix test-first (12 new tests went red before the fix), then sabotaged: undo the fix, the test must fail.

| Fix | Test | Sabotage result |
|---|---|---|
| R1 carry forward | test_products_past_the_budget_keep_their_last_range_marked_stale | no copy: 1 fail; copy shown as fresh: 1 fail |
| R1 track record | test_track_record_does_not_count_a_carried_range_twice | added after the first sabotage round passed (no test saw it): now 2 vs 1, fails |
| R2 cancel | test_a_cancelled_run_is_marked_failed_not_left_running | except Exception: 1 fail |
| R2 save error | test_a_run_that_cannot_save_is_marked_failed | swallowed save error: 1 fail |
| R3 deadline | test_a_run_stops_at_its_deadline (0.3 s deadline, 30 s fake) | no deadline: 1 fail |
| R4 onboarding budget | test_onboarding_run_uses_the_configured_call_budget | budget not passed: 1 fail |
| R5 tries | test_cost_log_counts_every_http_try_and_the_bytes_really_sent | count batches: 1 fail |
| R5 bytes | test_kumo_client_reports_its_tries_and_sends_compact_json | sending json= instead: still passes, because httpx 0.28 itself sends compact UTF-8 JSON; the count now reads the exact body we send, so it stays right if httpx changes |
| R6 setting | test_call_budget_setting_must_be_sensible[0,-1,10000] | no Field limits: 3 fail |

The shop-wide track record got the same `not is_stale` filter; it has no test of its own (the product one covers the rule).