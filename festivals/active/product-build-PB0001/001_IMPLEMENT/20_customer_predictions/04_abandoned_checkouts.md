---
fest_type: task
fest_id: 04_abandoned_checkouts.md
fest_name: abandoned_checkouts
fest_parent: 20_customer_predictions
fest_order: 4
fest_status: pending
fest_autonomy: medium
fest_created: 2026-12-02T20:44:13.41063+01:00
fest_tracking: true
---

# Task: abandoned checkouts

## Objective

#11: abandoned checkouts likely to come back. Needs a checkouts sync.

## Requirements

- [ ] Integration through Nango (CLAUDE.md): provider set up in Nango, sync script, importer into our tables, tenant test with sabotage.
- [ ] Backtest first: write the pass rule before running, run it with the 05_proof tool on real data, record it in docs/claims.md. Nothing shows in the app without a pass.

## Implementation

Test first, sabotage check, browser check, then `fest task completed` and commit (CLAUDE.md, How we build).

## Done When

- [ ] All requirements met
- [ ] Shown on Customers
