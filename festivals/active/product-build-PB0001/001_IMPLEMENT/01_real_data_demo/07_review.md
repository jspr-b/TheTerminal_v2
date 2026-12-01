---
fest_type: gate
fest_id: 07_review.md
fest_name: Code Review
fest_parent: 01_real_data_demo
fest_order: 7
fest_status: completed
fest_autonomy: low
fest_gate_id: review
fest_gate_type: review
fest_managed: true
fest_created: 2026-12-01T16:16:02.49758+01:00
fest_updated: 2026-12-01T18:31:04.432261+01:00
fest_tracking: true
fest_version: "1.0"
---


# Gate: Code Review

Review all code changes in this sequence for quality, correctness, and standards compliance.

## Review Checklist

### Code Quality

- [x] Code is readable and well-organized
- [x] Functions are focused (single responsibility)
- [x] Naming is clear and consistent
- [ ] No unnecessary complexity or duplication

### Standards Compliance

- [ ] Linting passes without warnings
- [x] Formatting is consistent
- [x] Project conventions are followed

### Error Handling & Security

- [x] Errors are handled appropriately
- [x] No secrets in code
- [x] Input validation present where needed
- [x] No obvious security issues

### Alignment

- [x] Changes align with sequence goal
- [x] No scope creep beyond what was requested

## Findings

Document any issues that must be addressed before commit.

Review by a separate reviewer (fresh context) over `git diff c324d9a^..HEAD` (45 files, ~900 lines), plus own secret scan.

**Critical Issues:** (must fix)

1. Products side list used the full overview list with world positions: rows, clicks and filters pointed at the wrong
   products on shops with > 150 sold products. Fixed in 08 (verified in the browser: 3 of 3 clicks select the clicked row).


Should-fix (all fixed in 08): header total mixed two counts; "In stock today 0" in the skyline and a 0-stock marker in
the attention strip; stock 0 flashing before the data source loads; substring check for "local database" in uci_load;
a timing-based test that could fail on a busy machine.

Found while fixing (own check): the 01/04 rewrite of the per-day units query still read the full history on UCI
(planner could not see the window size: 1.2 s). Fixed in 08 with fixed date bounds; EXPLAIN on UCI now uses
order_lines_time_idx.

Clean: tenant isolation (focus product_id filtered by merchant; test added in 06), SQL injection (only fixed SQL
pieces in f-strings), units=None reaching /command or Kumo code, React hook order, date window.
Secret scan of the diff: no keys; backend_v2/.env is git-ignored; only .env.example tracked.

**Suggestions:** (should consider)

- product_pairs builds the same 90-day line set up to 5 times (2.4 s -> 0.9 s measured now on UCI; fine for v1).
- Not ticked: "Linting passes without warnings": the frontend has no lint script and the backend no linter config;
  `tsc --noEmit` and the production build are clean instead.