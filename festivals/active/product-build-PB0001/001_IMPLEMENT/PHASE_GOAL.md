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

**Primary Goal:** Build the six sequences below, starting with those that need nothing from the owner (02, 03, 01 retries, 05 CI, 06 webhooks).

| Seq | Goal | Owner-blocked tasks |
|---|---|---|
| 01 kumo_resilience | Retries, backoff, call budget; first hosted run | first_hosted_run (key) |
| 02 complete_data | Refunds and fulfillments import; drop dead client code | none |
| 03 auto_refresh | Scheduler, stale by age, refresh status | none |
| 04 proof | Backtest tool, claims register | pilot_backtests (pilot store) |
| 05 operations | CI, API container, monitoring | none (hosting choice D-PP3 for deploy) |
| 06 compliance | Shopify privacy webhooks | terms_in_writing (owner) |

## Build order by milestone (CLAUDE.md "How we build"; sequence number = build order)

| Milestone (visible result) | Sequences | Waits on owner |
|---|---|---|
| 1. App on real shop data (UCI) | 01 real_data_demo | |
| 2. Real Kumo forecasts on the product page | 02 kumo_resilience (retries ✅, budget ✅, first hosted run), 03 proof (backtest tool) | NVIDIA key |
| 3. Data and forecasts refresh by themselves | 04 auto_refresh (stale 48 h ✅), 05 complete_data, 06 live_updates | read_all_orders request |
| 4. Backtests decide what is shown | 03 proof (claims register, pilot backtests) | pilot store |
| 5. App online at a real address | 07 operations, 08 compliance | hosting choice, Shopify level 2, NVIDIA terms |
| 6. Sign in with Shopify + subscription | 09 sign_in, 10 billing_and_account | Shopify app setup, billing decision |

Rules: `fest next` only; every task build → test first → sabotage check → browser check → fest tick → commit;
every sequence ends with gates and a demo for the owner. Owner-blocked tasks wait; the rest of their sequence goes on.
