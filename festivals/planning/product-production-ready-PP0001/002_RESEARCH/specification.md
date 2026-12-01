---
id: research-specification
aliases:
  - specification
  - spec
  - requirements
  - design
description: Template for requirements and design specification documents
research_type: specification
---

# Specification: the production-ready product

**Phase:** 002_RESEARCH | **Status:** Draft for owner review | **Date:** 2026-11-27

"Production-ready" here means: a real merchant can rely on it every day. Onboarding is excluded; the product
starts from "a merchant is signed in and their store is connected".

## A. Every page

1. Runs on the merchant's own Shopify data, never on demo data (demo mode only in local dev).
2. Every number carries its source chip (Shopify / Kumo / Our math); untested math carries "untested".
3. Kumo ranges are shown per product, never summed into store totals.
4. Probabilities as low / medium / high; nothing past 14 days.
5. When Kumo fails: last result stays, marked stale with its date. When Shopify sync fails: last data stays, marked with its sync time.
6. Empty, loading, error and "too few sales" states are designed, not blank.
7. No advice, no action buttons, no API details (CLAUDE.md).
8. Loads in under 2 s on a store with 500 products and 50,000 orders (to be measured).
9. Text never cut off; works at 1280 px and up.

## B. Per page (v1, Shopify only)

| Page | Must work | Kumo in v1 |
|---|---|---|
| Command | Globe with stock per location, location card, customer dots and card, store panel, needs attention | #1 demand per product; sell-out only after its backtest |
| Products | Products world, bought together (exact), track record | #1 ranges; track record from real past runs |
| Product page | Stock, sales, range, variants, bought together, track record | #1; #6 return rate once refunds are imported and backtested |
| Customers | Per-customer cards, no names/emails/phones | #9 next purchase / #10 return visit only after backtests |
| Ads, Money, Support | Locked previews with one connect card (connecting is onboarding) | none in v1 |

## C. Data and Kumo

1. Imports: locations, products, variants, inventory, customers, orders, refunds, fulfillments (checkouts optional).
2. Incremental sync on a schedule; a second import never duplicates (already tested).
3. Forecasts refresh on their own (proposal: nightly) and go stale by age (proposal: older than 48 h).
4. Hosted Kumo with retries, backoff on 429, a per-store call budget, and cost per store known.
5. Nothing personal to NVIDIA: no names, emails, street addresses (CLAUDE.md privacy rule, tested).
6. A prediction reaches merchants only after its backtest passes its pre-written rule; results in a claims register.

## D. Running it

1. Hosted backend, frontend and Postgres (proposal: Supabase Postgres, already the auth provider) with backups.
2. CI on every push: backend tests on Postgres, frontend typecheck and build, the REA bundle audit gate.
3. Secrets only in the host's secret store; production build refuses dev flags (already enforced in next.config.js).
4. Error tracking and an uptime check on the API and on Kumo/Nango calls; an alert when forecasts go stale for every store.
5. Shopify compliance: the three mandatory privacy webhooks, protected customer data approval (addresses are shown), a data retention rule.
6. NVIDIA terms in writing for commercial use of Relational and Tabular (PLAN.md step 1).

## E. Ready to ship when

- A pilot store has run on it for 14 days: forecasts refreshed daily, track record filled from real results.
- Every shown prediction is in the claims register with a pass.
- CI green, production build and bundle audit clean, monitoring live, compliance webhooks tested.
- Owner has clicked through every page on the pilot store's data.
