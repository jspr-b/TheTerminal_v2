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

## Build order by milestone (CLAUDE.md "How we build"; sequence number = build order; updated 2026-12-02)

| Milestone | Sequences | Waits on owner |
|---|---|---|
| 1. App on real shop data (UCI) | 01 real_data_demo ✅ | |
| 2. Real Kumo forecasts in the app | 02 kumo_resilience ✅, 03 realistic_demo_shop, 04 onboarding | Allow click on the test store |
| 3. Backtests decide what is shown | 05 proof | pilot store (pilot backtests) |
| 4. Runs by itself, all Shopify data | 06 auto_refresh, 07 complete_data | read_all_orders request |
| 4b. More Shopify predictions (ideas #2-#6) | 08 daily_demand, 09 sellout_risk, 10 location_demand, 11 returns, 12 delivery_delay | pilot store for real-merchant backtests |
| 5. Live and online at a real address | 13 live_updates, 14 operations, 15 compliance | hosting choice, Shopify level 2, NVIDIA terms |
| 6. Sign in with Shopify + subscription (= production v1) | 16 sign_in, 17 billing_and_account | billing decision |
| After v1: more predictions and data sources | 18 customer_predictions (#7, #9-#12), 19 stripe_payments (#27-#34), 20 ads (#13-#22), 21 gorgias_support (#23-#26), 22 combined_predictions (#35-#42) | Google Ads token, Meta app review |

Rules: `fest next` only; every task build → test first → sabotage check → browser check → fest tick → commit;
every sequence ends with gates and a demo for the owner. Owner-blocked tasks wait; the rest of their sequence goes on.
