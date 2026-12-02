---
fest_type: gate
fest_id: 05_review.md
fest_name: Code Review
fest_parent: 02_kumo_resilience
fest_order: 5
fest_status: completed
fest_autonomy: low
fest_gate_id: review
fest_gate_type: review
fest_managed: true
fest_created: 2026-12-01T14:49:13.923604+01:00
fest_updated: 2026-12-02T20:19:22.007238+01:00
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
- [x] No unnecessary complexity or duplication (one repeated scan per batch: R-S4)

### Standards Compliance

- [ ] Linting passes without warnings (open: ruff reports 23 style-only items in these files, 81 repo-wide, mostly import order and `datetime.UTC`; no project lint config exists yet; CI task 09/01 sets it up)
- [ ] Formatting is consistent (open: same, no formatter configured; 09/01)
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

**Critical Issues:** (must fix)

None. Reviewer (read-only helper, 2026-12-02) on `git diff a64a822^..HEAD` for kumo.py, forecast.py, config.py,
007_kumo_cost.sql, test_kumo.py, test_forecasts.py, backtest.py: tenant filter on every query, parameterised SQL, key never
logged (only the exception type is stored), payload = product id, type and daily units/orders/revenue only, leak guard
tested, consent checked on both run paths. Own secret scan of added lines: no key patterns; `backend_v2/.env` git-ignored.

**Should fix (done in 07_iterate, test-first):**
- R1 Products cut by the call budget lose their forecast and show "too few sales" (forecast.py 43-52, ontology.py 99-114).
- R2 A run can stay `running` forever: cancel not caught; save and finish outside the try (forecast.py 65-72).
- R3 No overall time limit: one run can take hours with retries (kumo.py 337-376).
- R4 Onboarding run ignores the configured call budget (onboarding.py 82).
- R5 Cost log counts batches not HTTP attempts, and estimates bytes from a different serialisation (forecast.py 61-62).
- R6 `kumo_max_calls_per_run` not validated: 0 or negative silently hides all forecasts (config.py 17).

**Suggestions:** (should consider)