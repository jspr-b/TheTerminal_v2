---
fest_type: task
fest_id: 02_customer_addresses.md
fest_name: customer_addresses
fest_parent: 02_realistic_demo_shop
fest_order: 2
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-01T19:59:45.939021+01:00
fest_updated: 2026-12-01T20:03:02.792388+01:00
fest_tracking: true
---


# Task: customer addresses

## Objective

Every customer (and every guest order) gets a home city drawn at random, weighted by how many people live there: London most often, small towns still possible. Same customer, same city on every order.

## Requirements

- [x] Weighted draw per country, fixed seed (same result every run)
- [x] Map position near the town centre (small random offset), postcode area left empty: no made-up street addresses
- [x] Test: share follows population, small towns appear, customers stay in their own country; sabotage with a uniform draw fails

## Findings

- `scripts/uci_simulate.py` homes: weighted draw by population per country (fixed seed per customer id), point spread over a
  disc around the centre (0.6 km for a village, ~12 km for London). Guest orders get their own home. No postcodes or streets.
- On the UCI shop (1.9 s): 5,844 customers, 39,488 orders placed. UK: 5,334 customers in 1,576 towns; London 696,
  Birmingham 65, Leeds 48. By town size: 4.1% under 2,000 people, 11.8% 2,000-10,000, 39.3% 10,000-100,000, 44.7% bigger.
- Tests: share follows population (Big City / Town within 1-2 points, Village still appears), same home every run,
  own country, distance from centre, database run (customer's home on the order, guest has a town, no postcodes/streets,
  re-run identical). Sabotage: uniform draw fails 2; orders ignoring the customer's home fails 1 (first version of that
  test passed under sabotage; tightened to compare the exact map position).

## Done When

- [x] All requirements met