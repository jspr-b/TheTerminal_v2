---
fest_type: task
fest_id: 05_honest_source_labels.md
fest_name: honest_source_labels
fest_parent: 01_real_data_demo
fest_order: 5
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-01T16:25:09.860442+01:00
fest_updated: 2026-12-01T18:19:24.483017+01:00
fest_tracking: true
---


# Task: honest source labels

## Objective

Chips and texts name the real source: UCI data is not called Shopify, and missing stock data is not shown as 0 in stock.

## Requirements

- [x] Source of each merchant/integration drives the chip
- [x] No stock data shows as 'no stock data', not 0
- [x] Test for both

## Findings

- Owner approved the "where / now / becomes" table on 2026-12-01 ("start with the other tasks").
- Backend: `GET /merchants/{id}/data-source` (label Shopify/UCI from the orders' source, has_stock, note). Products overview and
  product page return `units: null` and no sell-out when a shop has no stock levels. Tests `tests/test_data_source.py` (4);
  sabotage (has_stock always true) fails 2. Full suite 446 passed.
- Frontend: SourceChip shows the real source; 13 hard-coded "Shopify" chips replaced; stock shows "no stock data" / "-"
  everywhere it was 0 (product page, Products list, 3D cards, Command store and location panels, attention strip);
  no run-out alerts on unknown stock; Products header and answer line flow together (no overlap at 900 px).
- Browser check on the UCI shop (1440 and 900 px): Command, Products, product page, Customers: 0 console errors, 0 "Shopify"
  data labels (the 8 on Customers are "Connect Shopify" integration buttons, correct). Screens m1-*.png in scratch.
- Not changed on purpose: texts about Shopify features (fulfillments, tags, fraud check) stay "Shopify".

## Done When

- [x] All requirements met