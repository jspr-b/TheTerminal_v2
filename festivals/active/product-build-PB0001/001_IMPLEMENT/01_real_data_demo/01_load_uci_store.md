---
fest_type: task
fest_id: 01_load_uci_store.md
fest_name: load_uci_store
fest_parent: 01_real_data_demo
fest_order: 1
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-01T16:15:55.887702+01:00
fest_updated: 2026-12-01T16:20:22.266976+01:00
fest_tracking: true
---


# Task: load uci store

## Objective

Load the UCI Online Retail II shop (real UK online shop, CC BY 4.0, already in experiments/kumo_test/data/clean) into the local database as a demo merchant: locations, products, variants, stock, orders, order lines, customers at city level only.

## Requirements

- [x] Script backend_v2/scripts/uci_seed.py, local DB only
- [x] Merchant and pages say the data is UCI, not a Shopify customer's
- [x] No names, emails or street addresses
- [x] Test: row counts match the source; a second load adds no duplicates

## Done When

- [x] All requirements met