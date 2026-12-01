---
fest_type: gate
fest_id: 06_testing.md
fest_name: Testing and Verification
fest_parent: 01_real_data_demo
fest_order: 6
fest_status: completed
fest_autonomy: medium
fest_gate_id: testing
fest_gate_type: testing
fest_managed: true
fest_created: 2026-12-01T16:16:02.497187+01:00
fest_updated: 2026-12-01T18:21:47.009988+01:00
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
- [ ] Recovery paths work correctly

## Verification

- [x] Build completes without warnings
- [x] No regressions introduced
- [ ] Coverage meets project requirements

## Findings

- Backend: 447 passed, 2 skipped (`sh tests/run_on_plain_postgres.sh`, real Postgres). New this sequence: test_uci_load (5),
  pairs at real size (best sellers, focus, 400 products, cross-shop focus), summary with 300k old lines, test_data_source (4).
  Every new test has a sabotage run that fails: no upsert, no node cap, old full-history query, has_stock forced true,
  shop filter removed from pairs (isolation).
- Integration: the full app ran on the UCI shop (1,014,945 order lines) in the browser: Command, Products (1440 and 900 px),
  product page, Customers with 0 console errors (docs/demos/m1-uci-shop.md, screens m1-*.png).
- Invalid input: product_id "not-a-uuid" -> 422 with the field named; no token -> 401; another shop's product id -> not shown;
  uci_load against a non-local database -> refused with "uci_load only writes to a local database".
- Production build (`next build` in a copy, dev-only env unset): compiled, 0 warnings, 10 routes; `tsc --noEmit` clean.
- Not ticked: "Recovery paths work correctly": no recovery path was added in this sequence (Kumo retries were 02).
  "Coverage meets project requirements": the project sets no coverage number, and the frontend has no unit tests
  (checked in the browser instead). Both stay open on purpose.