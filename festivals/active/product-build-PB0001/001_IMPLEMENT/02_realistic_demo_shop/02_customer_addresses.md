---
fest_type: task
fest_id: 02_customer_addresses.md
fest_name: customer_addresses
fest_parent: 02_realistic_demo_shop
fest_order: 2
fest_status: pending
fest_autonomy: medium
fest_created: 2026-12-01T19:59:45.939021+01:00
fest_tracking: true
---

# Task: customer addresses

## Objective

Every customer (and every guest order) gets a home city drawn at random, weighted by how many people live there: London most often, small towns still possible. Same customer, same city on every order.

## Requirements

- [ ] Weighted draw per country, fixed seed (same result every run)
- [ ] Map position near the town centre (small random offset), postcode area left empty: no made-up street addresses
- [ ] Test: share follows population, small towns appear, customers stay in their own country; sabotage with a uniform draw fails

## Done When

- [ ] All requirements met
