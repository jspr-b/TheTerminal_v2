---
fest_type: festival
fest_id: PB0001
fest_name: product-build
fest_status: active
fest_created: 2026-12-01T14:48:36.718766+01:00
fest_updated: 2026-12-01T14:50:23.229927+01:00
fest_tracking: true
---



# Product build (PB0001)

**Status:** Planning | **Created:** 2026-11-27

## Festival Objective

**Primary Goal:** Build what PP0001 found missing between today's app and a production-ready product (onboarding excluded).

**Vision:** The product runs on real stores and real hosted Kumo, refreshes by itself, shows only backtested predictions, and runs with CI, monitoring and Shopify compliance.

## Sequences

| Seq | Goal | Owner-blocked tasks |
|---|---|---|
| 01 kumo_resilience | Retries, backoff, call budget; first hosted run | first_hosted_run (key) |
| 02 complete_data | Refunds and fulfillments import; drop dead client code | none |
| 03 auto_refresh | Scheduler, stale by age, refresh status | none |
| 04 proof | Backtest tool, claims register | pilot_backtests (pilot store) |
| 05 operations | CI, API container, monitoring | none (hosting choice D-PP3 for deploy) |
| 06 compliance | Shopify privacy webhooks | terms_in_writing (owner) |

## Success Criteria

- [ ] All non-owner-blocked tasks done with tests (TDD, sabotage check for safety tests)
- [ ] Owner-blocked tasks done once the key, pilot store and terms arrive
- [ ] Backend suite and frontend typecheck/build green in CI

## Complete When

- [ ] All sequences completed
- [ ] PP0001 release check (14 days on the pilot store) passed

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
