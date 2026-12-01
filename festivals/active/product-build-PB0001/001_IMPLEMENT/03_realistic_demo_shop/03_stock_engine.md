---
fest_type: task
fest_id: 03_stock_engine.md
fest_name: stock_engine
fest_parent: 03_realistic_demo_shop
fest_order: 3
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-01T19:59:45.939392+01:00
fest_updated: 2026-12-01T20:40:07.262029+01:00
fest_tracking: true
---


# Task: stock engine

## Objective

A stock engine that behaves like a real online shop over the full sales history: warehouses, reorder points, supplier lead times, case-size orders, restock deliveries, stock-outs at the edge, discontinued products, daily snapshots. Real sales drive it.

## Requirements

- [x] Two UK warehouses with realistic split (nearest warehouse ships)
- [x] Per product: supplier lead time, safety stock, reorder point, order in case packs; new products stocked before their first sale; slow movers and discontinued products
- [x] Stock never negative; current stock varies (some products near zero, some overstocked)
- [x] Tests incl. sabotage (no reorders -> fails)

## Findings

- `scripts/uci_simulate.py` stock engine: warehouses Milton Keynes (main) and Warrington (north); UK orders ship from the
  nearest, abroad from main. Per product (fixed seed): supplier lead time 5-9 / 10-21 / 28-45 days (local/EU/overseas),
  1 in 10 deliveries late by 30-100%, safety stock = demand swings + 3-10 days' cover, reorder point, box sizes
  1..576, one delivery lasts 21-60 days. Real sales drive it day by day; the other warehouse helps out when one runs dry;
  a sale that still cannot be covered is a rush delivery. First delivery 1-10 days before the first sale; no reorders
  after a product's last sale (leftovers stay). Last 28 days of stock written as snapshots.
- UCI shop: whole demo start 72 s (was 7+ min: the loader now writes the warehouse on each line, and tables are analysed
  after loading). 106,247 supplier deliveries, fill rate 93.2% (big wholesale orders cause the gaps). Today: 163 products
  out of stock while selling, 155 under a week, 642 one to four weeks, 952 one to three months, 931 overstocked, 1,820
  stopped selling with stock left, 1,392 with a delivery on its way. Main ships 25,205 orders, North 14,311.
- Tests (8 new): never negative, whole boxes, fill rate >= 95% on steady demand, new product stocked first, no reorders
  after the last sale, same result every run, nearest warehouse, database run (2 warehouses, every line shipped,
  re-run identical), loader writes the warehouse (nothing rewritten later). Sabotage: no reorders fails 2; loader always
  "main" fails 1 (first version passed: fixture lived near main; added a northern town). Removing safety stock does NOT
  fail the tests (steady demand barely needs it): known gap.
- Also fixed: dev_demo.sh removes demo databases left by abrupt stops (2.9 GB had piled up and filled the disk) and
  runs the throwaway database with small write-ahead logs. 461 backend tests pass.

## Done When

- [x] All requirements met