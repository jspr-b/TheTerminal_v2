# Festival TODO - Product build (PB0001)

**Goal**: Close PP0001's gaps.
**Status**: Planning

| Seq | Goal | Owner-blocked tasks |
|---|---|---|
| 01 kumo_resilience | Retries, backoff, call budget; first hosted run | first_hosted_run (key) |
| 02 complete_data | Refunds and fulfillments import; drop dead client code | none |
| 03 auto_refresh | Scheduler, stale by age, refresh status | none |
| 04 proof | Backtest tool, claims register | pilot_backtests (pilot store) |
| 05 operations | CI, API container, monitoring | none (hosting choice D-PP3 for deploy) |
| 06 compliance | Shopify privacy webhooks | terms_in_writing (owner) |

## Blockers

- NVIDIA key (01/03), pilot store (04/03), NVIDIA and Shopify terms (06/02)

## Build order by milestone (CLAUDE.md "How we build"; sequence number = build order)

| Milestone (visible result) | Sequences | Waits on owner |
|---|---|---|
| 1. App on real shop data (UCI) | 01 real_data_demo ✅ | |
| 1b. Every page judgeable: real extras + simulated homes, stock, order details | 02 realistic_demo_shop | |
| 2. Real Kumo forecasts on the product page | 03 kumo_resilience (retries ✅, budget ✅, first hosted run), 04 proof (backtest tool) | NVIDIA key |
| 3. Data and forecasts refresh by themselves | 05 auto_refresh (stale 48 h ✅), 06 complete_data, 07 live_updates | read_all_orders request |
| 4. Backtests decide what is shown | 04 proof (claims register, pilot backtests) | pilot store |
| 5. App online at a real address | 08 operations, 09 compliance | hosting choice, Shopify level 2, NVIDIA terms |
| 6. Sign in with Shopify + subscription | 10 sign_in, 11 billing_and_account | Shopify app setup, billing decision |

Rules: `fest next` only; every task build → test first → sabotage check → browser check → fest tick → commit;
every sequence ends with gates and a demo for the owner. Owner-blocked tasks wait; the rest of their sequence goes on.
