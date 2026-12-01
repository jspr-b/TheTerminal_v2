---
fest_type: task
fest_id: 03_pairs_at_real_size.md
fest_name: pairs_at_real_size
fest_parent: 01_real_data_demo
fest_order: 3
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-01T16:25:09.858182+01:00
fest_updated: 2026-12-01T17:29:31.140343+01:00
fest_tracking: true
---


# Task: pairs at real size

## Objective

The bought-together data must work for a shop of real size: answer in under 2 s and well under 5 MB.

## Requirements

- [x] Pairs limited server-side (e.g. top products by orders and the strongest links), with a test
- [x] 3D Products view starts on the UCI shop
- [x] Test with many products

## Findings

- Pairs endpoint sends the PAIR_MAX_NODES=150 best sellers (+ the focus product and its partners), at most 600 links, with `total_products`. Commit 8a945fa.
- UCI shop, measured: 175 MB / 63 s -> 94 KB / 2.4 s; browser memory 663 MB -> 101 MB; 3D view starts.
- Tests: best sellers only, focus product included, and (added after review) 400 products -> 150 nodes, < 200 KB. Sabotage (no cap) fails.
- Side issues seen: all nodes grey (UCI has no product types), header text overlaps in a narrow window -> 05.

## Done When

- [x] All requirements met