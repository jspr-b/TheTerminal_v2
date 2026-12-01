---
fest_type: task
fest_id: 01_full_history.md
fest_name: full_history
fest_parent: 04_complete_data
fest_order: 1
fest_status: pending
fest_autonomy: medium
fest_created: 2026-12-01T15:11:47.392801+01:00
fest_tracking: true
---

# Task: full history

## Objective

Import every order the shop has, not only the last 60 days. Needs `read_all_orders` next to `read_orders` (Shopify approval for a Partner-organisation app: Dev Dashboard → Settings → Access requests).

## Requirements

- [ ] Nango Shopify scopes include read_orders + read_all_orders
- [ ] Import pages through all history without timeouts (resumable, per-page upserts)
- [ ] Test: an order older than 60 days in the fake source lands in the database
- [ ] OWNER: request read_all_orders access in the Shopify Dev Dashboard

## Done When

- [ ] All requirements met
