---
fest_type: gate
fest_id: 08_iterate.md
fest_name: Review Results and Iterate
fest_parent: 01_real_data_demo
fest_order: 8
fest_status: completed
fest_autonomy: medium
fest_gate_id: iterate
fest_gate_type: iterate
fest_managed: true
fest_created: 2026-12-01T16:16:02.497896+01:00
fest_updated: 2026-12-01T18:31:04.46505+01:00
fest_tracking: true
fest_version: "1.0"
---


# Gate: Review Results and Iterate

Address all findings from testing and code review. Iterate until the sequence meets quality standards.

## Findings to Address

### From Testing

- [x] No failures in 06. Open items there (no recovery path in this sequence, no coverage target) need no fix.

### From Code Review

- [x] Critical: side list positions -> `worldData` returns the products that match `items`; the page passes `world.products`.
- [x] Header count -> `total` is the pairs endpoint's `total_products`, label says "sold in 90 days".
- [x] Stock 0 shown when unknown -> SalesSkyline `stock: number | null` ("In stock today: No stock data"); AttentionStrip
  Bar skips the stock marker for null.
- [x] Stock 0 flash before the source loads -> StorePanel/LocationPanel treat "not loaded" as unknown ("stock ..." / "Loading...").
- [x] uci_load local check -> `urlparse(url).hostname`.
- [x] Flaky timing test -> replaced by a query-plan test (`test_daily_units_read_only_the_window_not_the_full_history`):
  sabotage with the old query fails it.
- [x] Own find: per-day units still scanned all history -> fixed date bounds (`daily_params`); UCI plan uses the index.
- [x] Suggestions done: simpler `chosen`; data_source reads one row and falls back to "Shopify" for a shop with no orders yet;
  Products answer line uses `has_stock`; uci_load docstring notes re-runs do not move dates.
- [ ] Not done on purpose: pairs set built 5 times (0.9 s on UCI now; revisit if a pilot shop is slower).

## Iteration

For each finding:

1. Fix the issue
2. Re-run affected tests
3. Verify linting passes

## Definition of Done

- [x] All critical findings fixed
- [x] All tests pass after changes
- [ ] Linting passes
- [x] Code review findings addressed
- [x] Ready to commit

## Findings

Backend 447 passed, 2 skipped; `tsc --noEmit` clean; browser check on UCI: 150 list rows all in the 3D world, clicks on rows 0/5/40 select that product, 0 console errors. "Linting passes" stays open: no linter is set up (see 07).