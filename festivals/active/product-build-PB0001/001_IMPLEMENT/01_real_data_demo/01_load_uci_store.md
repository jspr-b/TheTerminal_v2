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
- [ ] Merchant and pages say the data is UCI, not a Shopify customer's
- [x] No names, emails or street addresses
- [x] Test: row counts match the source; a second load adds no duplicates

## Findings

- Built `backend_v2/scripts/uci_load.py` (the requirement's name `uci_seed.py` was changed to `uci_load.py`); `DEMO_DATA=uci sh scripts/dev_demo.sh` loads it.
- Loaded: 4,707 products, 5,852 customers, 39,516 orders, 1,014,945 lines in ~51 s (COPY + upsert). Commit c324d9a.
- Tests: `tests/test_uci_load.py` (5). Sabotage: removing the upsert fails the re-run test.
- Privacy: UCI has customer ids and countries only; no names, emails, addresses are loaded.
- Merchant name and every row's `source` say UCI. **Not yet on screen:** Command chips still say SHOPIFY. Covered by 05_honest_source_labels.

## Done When

- [ ] All requirements met