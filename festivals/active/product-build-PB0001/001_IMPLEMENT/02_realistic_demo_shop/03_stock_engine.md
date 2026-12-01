---
fest_type: task
fest_id: 03_stock_engine.md
fest_name: stock_engine
fest_parent: 02_realistic_demo_shop
fest_order: 3
fest_status: pending
fest_autonomy: medium
fest_created: 2026-12-01T19:59:45.939392+01:00
fest_tracking: true
---

# Task: stock engine

## Objective

A stock engine that behaves like a real online shop over the full sales history: warehouses, reorder points, supplier lead times, case-size orders, restock deliveries, stock-outs at the edge, discontinued products, daily snapshots. Real sales drive it.

## Requirements

- [ ] Two UK warehouses with realistic split (nearest warehouse ships)
- [ ] Per product: supplier lead time, safety stock, reorder point, order in case packs; new products stocked before their first sale; slow movers and discontinued products
- [ ] Stock never negative; current stock varies (some products near zero, some overstocked)
- [ ] Tests incl. sabotage (no reorders -> fails)

## Done When

- [ ] All requirements met
