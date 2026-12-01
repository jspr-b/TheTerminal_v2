---
fest_type: task
fest_id: 02_real_data_demo.md
fest_name: real_data_demo
fest_parent: 01_real_data_demo
fest_order: 2
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-01T16:15:55.888117+01:00
fest_updated: 2026-12-01T16:25:09.908874+01:00
fest_tracking: true
---


# Task: real data demo

## Objective

Run the app on the UCI shop and check every page in the browser (no Playwright).

## Requirements

- [x] Command, Products list and product page load with real behaviour
- [x] Screens and a short demo note for the owner
- [x] Anything that breaks on real data becomes a task

## Findings

- Checked in the browser (no Playwright): Command and the product page work; the Products list did NOT (3D view could not start, 175 MB pairs). Fixed later by 03.
- Screens in `~/.hermes/cache/scratch/uci-*.png`, notes in `docs/demos/m1-uci-shop.md`.
- Three problems became tasks 03, 04, 05 (commit 36b629a).
- Re-ticked at the sequence demo (01/09): every page works on the UCI shop, see docs/demos/m1-uci-shop.md.

## Done When

- [x] All requirements met