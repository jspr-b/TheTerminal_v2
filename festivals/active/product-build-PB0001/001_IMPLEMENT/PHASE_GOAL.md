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

## Build order (docs/production-v1.md, reverse path read bottom-up; sequence number = build order)

| Seq | Contents | Waits on owner |
|---|---|---|
| 01 kumo_resilience | retries ✅, call budget ✅, first hosted run | NVIDIA key (first run only) |
| 02 proof | backtest tool, claims register, pilot backtests | pilot store (pilot part only) |
| 03 auto_refresh | Kumo schedule from the budget, stale after 48 h ✅, refresh status | |
| 04 complete_data | full history (read_all_orders), refunds, fulfillments | read_all_orders request |
| 05 live_updates | Shopify webhooks, safety sync, Kumo after big changes | |
| 06 operations | CI, API container, monitoring | hosting choice (deploy only) |
| 07 compliance | Shopify privacy webhooks, terms | Shopify level 2, NVIDIA terms |
| 08 sign_in | Shopify OAuth, connect + import, real session | Shopify app setup |
| 09 billing_and_account | subscription, account, legal | billing decision |

Rule: work strictly with `fest next`; run each sequence's testing, review, iterate and commit gates before moving on.
A sequence with an owner-blocked task finishes its other tasks and gates; the blocked task is picked up when unblocked.
