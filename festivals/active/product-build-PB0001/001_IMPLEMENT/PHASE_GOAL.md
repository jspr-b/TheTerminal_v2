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

## Build order (docs/production-v1.md, reverse path read bottom-up)

| Order | Sequence | Waits on owner |
|---|---|---|
| 1 | 01 kumo_resilience (retries done; batching, budget, cost; first hosted run) | NVIDIA key |
| 2 | 04 proof: backtest tool, #1 on public data | |
| 3 | 03 auto_refresh: Kumo schedule from measured cost, stale age | |
| 4 | 02 complete_data: full history (read_all_orders), refunds, fulfillments | read_all_orders request |
| 5 | 07 live_updates: Shopify webhooks, safety sync | |
| 6 | 05 operations + 06 compliance: online, CI, monitoring, privacy webhooks | hosting choice, Shopify level 2 |
| 7 | 04 proof: pilot backtests; 14-day pilot (store connected by hand) | pilot store |
| 8 | 08 sign_in: Shopify OAuth, connect + import, real session | Shopify app setup |
| 9 | 09 billing_and_account: subscription, account, legal | billing decision |
