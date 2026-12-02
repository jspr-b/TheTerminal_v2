---
fest_type: task
fest_id: 04_products_split_view.md
fest_name: products_split_view
fest_parent: 22_realistic_demo_shop
fest_order: 4
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-01T20:55:14.887024+01:00
fest_updated: 2026-12-01T21:03:58.912039+01:00
fest_tracking: true
---


# Task: products split view

## Objective

Products page: galaxy and product cards side by side in one view (owner approved mockup docs/mockups/products-split.html on 2026-12-01). With thousands of products the galaxy was one big bubble.

## Requirements

- [x] Galaxy: top 30 best sellers big, coloured by type, names only on hover (owner change, 2026-12-01; first build showed the top 10 always); the rest as small faint dots in the background; only each product's 3 strongest pairs drawn; products spread out, no clump
- [x] Cards on the right, always visible: rank, sold 28 days, small daily bars, Kumo's likely 14-day range (or 'too few sales'), bought with
- [x] Hover a card lights its product; hover a product lights its card; click either: galaxy flies to it and the card opens with details
- [x] Checked in the browser on the UCI shop (1440 and 900 px), no console errors

## Findings

- Engine (world/engine.ts): TOP=30 best sellers (most orders, 90 days) in a force layout; the rest as small faint dots
  on a ring behind them; names on the top 10 (others on hover); idle lines only each product's 3 strongest pairs; a
  selected product gathers its 8 strongest partners (was all: 100+ for a Christmas best seller, unreadable). Ball size
  relative to the shop's biggest seller (sizes were tuned for 16 products: giant balls on UCI).
- New world/ProductCards.tsx: rank, sold 28 days, daily bars, Kumo's 14-day range or "too few sales", bought with;
  a selected card opens: stock, sold 14 days, run-out (when shown), bought-in-the-same-order list (clickable), product page.
  Hover card <-> product both ways (engine hover()/onHover), click either: galaxy flies, card opens and scrolls into view.
  In the galaxy the in-world detail card is off (setDetail); Skyline and Cards keep the slide-in list.
- Narrow screens (< 1000 px stage): the cards slide in from a "Best sellers" handle so the galaxy keeps its room.
- Browser on UCI: 1440 px overview, hover, select (8 partners, card opened); 900 px closed and open (30 cards);
  Skyline view still uses the old list. 0 console errors, tsc clean.
- Hover now lights only the 8 strongest partners' lines (was all 100+ for the #1 best seller).
- Seen, not in this task: all balls grey until product types exist (06_real_extras); the Skyline with 150 rows is dense.

## Done When

- [x] All requirements met