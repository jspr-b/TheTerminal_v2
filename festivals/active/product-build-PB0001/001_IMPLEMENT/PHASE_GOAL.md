---
fest_type: phase
fest_id: 001_IMPLEMENT
fest_name: IMPLEMENT
fest_parent: product-build-PB0001
fest_order: 1
fest_status: pending
fest_created: 2026-12-01T14:48:36.76042+01:00
fest_phase_type: implementation
fest_tracking: true
---

# Phase Goal: 001_IMPLEMENT

**Phase:** 001_IMPLEMENT | **Status:** Pending | **Type:** Implementation

## Phase Objective

> Old numbering from the first plan; the current order is the "Build order by milestone" table.

**Primary Goal:** Build the six sequences below, starting with those that need nothing from the owner (02, 03, 01 retries, 05 CI, 06 webhooks).

| Seq | Goal | Owner-blocked tasks |
|---|---|---|
| 01 kumo_resilience | Retries, backoff, call budget; first hosted run | first_hosted_run (key) |
| 02 complete_data | Refunds and fulfillments import; drop dead client code | none |
| 03 auto_refresh | Scheduler, stale by age, refresh status | none |
| 04 proof | Backtest tool, claims register | pilot_backtests (pilot store) |
| 05 operations | CI, API container, monitoring | none (hosting choice D-PP3 for deploy) |
| 06 compliance | Shopify privacy webhooks | terms_in_writing (owner) |

## Build order by milestone (CLAUDE.md "How we build"; sequence number = build order; reordered by the owner 2026-12-02: integrations, endpoints and security first)

| Milestone | Sequences | Waits on owner |
|---|---|---|
| 1. App on real shop data (UCI) | 01 real_data_demo ✅ | |
| 2. Real Kumo forecasts in the app | 02 kumo_resilience ✅ | |
| 3. A real shop can connect safely | 03 onboarding, 04 sign_in, 05 compliance | Allow click; NVIDIA terms, Shopify level 2 |
| 4. All data in: every Shopify type, then Stripe, Gorgias, Ads (integration, endpoints, pages; predictions only after real history) | 06 complete_data, 07 stripe_payments, 08 gorgias_support, 09 ads | read_all_orders request, Stripe test account, Gorgias trial, Google Ads token, Meta review |
| 5. Backtests decide what shows; runs and updates by itself | 10 proof, 11 auto_refresh, 12 live_updates | pilot store |
| 6. Online + subscription (= production v1) | 13 operations, 14 billing_and_account | hosting, billing decision |
| 7. More predictions | 15 daily_demand, 16 sellout_risk, 17 location_demand, 18 returns, 19 delivery_delay, 20 customer_predictions, 21 combined_predictions | pilot store |
| Later, only if still needed | 22 realistic_demo_shop (made-up extras on the UCI demo shop) | |

Progress board: docs/demos/integration-flow.html (journey, every source from app to screen, security).

Rules: `fest next` only; every task build → test first → sabotage check → browser check → fest tick → commit;
every sequence ends with gates and a demo for the owner. Owner-blocked tasks wait; the rest of their sequence goes on.
