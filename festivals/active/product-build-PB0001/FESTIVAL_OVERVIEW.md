# Festival Overview: Product build

## Problem Statement

**Current State:** Pages are built and approved but run on demo data; Kumo has no retries, nothing refreshes by itself, refunds/fulfillments are not imported, there is no CI, monitoring or Shopify privacy webhooks. REA bundle check (2026-11-27, evidence ev_ae7c68a0…): 7 backend routes have no caller because no scheduler or admin uses them; getCityCustomers is dead code; the dev bundle holds only opened pages.

**Desired State:** Every gap in PP0001's plan closed.

**Why This Matters:** Without it a real merchant cannot rely on the app.

## Scope

### In Scope

| Seq | Goal | Owner-blocked tasks |
|---|---|---|
| 01 kumo_resilience | Retries, backoff, call budget; first hosted run | first_hosted_run (key) |
| 02 complete_data | Refunds and fulfillments import; drop dead client code | none |
| 03 auto_refresh | Scheduler, stale by age, refresh status | none |
| 04 proof | Backtest tool, claims register | pilot_backtests (pilot store) |
| 05 operations | CI, API container, monitoring | none (hosting choice D-PP3 for deploy) |
| 06 compliance | Shopify privacy webhooks | terms_in_writing (owner) |

### Out of Scope

- Onboarding (sign-up, install, connect, billing)
- New integrations; Kumo Forecast/Anomaly in production (D008)

## Notes

Research and decisions: festivals/planning/product-production-ready-PP0001.
