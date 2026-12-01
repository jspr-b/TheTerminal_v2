# Implementation Plan: from today to a production-ready product

Becomes an implementation festival after the owner answers D-PP1 to D-PP5. Open KF0001 tasks are reused, not copied.

## Order

| # | Sequence | Goal | Reuses | Blocked by |
|---|----------|------|--------|------------|
| 1 | Real Kumo on | Key in .env, first hosted run end to end, #7 Tabular retest, retries and 429 backoff, cost per store measured | KF0001 01/02 | Owner: new NVIDIA key |
| 2 | Complete data | Import refunds and fulfillments (checkouts optional) through Nango, with isolation and privacy tests | KF0001 07/01, 08/01 | none |
| 3 | Refresh by itself | Scheduled Shopify sync and nightly Kumo run per store, stale by age, alert when every store is stale | KF0001 03/03 | D-PP4 |
| 4 | Proof | One backtest tool, claims register, pass rules written first; run #1, #3, #6 on the pilot store | KF0001 04, 06/02 | Pilot store (D-PP5) |
| 5 | Pages on real data | Command, Products, product page, Customers on the pilot store: cross-check every endpoint per product, empty/error/stale states, 2 s load on a large store | KF0001 11/04 | 2, 4 |
| 6 | Session seam | Frontend uses the signed-in merchant's session instead of the dev token (login screens stay in the onboarding festival) | none | onboarding festival |
| 7 | Run it | Hosting, CI (backend tests, frontend build, REA bundle audit), secrets, error tracking, uptime checks, backups | SM0001 REA gate | D-PP3 |
| 8 | Shopify compliance | Mandatory privacy webhooks, protected customer data approval, data retention, NVIDIA terms in writing | PLAN.md step 1 | Owner: Shopify + NVIDIA answers |
| 9 | Release check | 14 days on the pilot store, track record from real results, owner click-through on every page | none | 1-8 |

Sequences 1, 2 and 7 can start in parallel. 4 and 5 need the pilot store.

## Not in this plan

Onboarding (sign-up, install, connect, billing), new integrations, Kumo Forecast/Anomaly in production (D008).

## Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| #1 does not pass on the pilot store | Medium | High | Show only what passes; track record makes misses visible |
| Kumo cost or rate limits too high for large stores | Medium | Medium | Measure in sequence 1; batch 160 items per call (kumo-integrations-map.md) |
| No pilot store soon | High | High | Sequences 1, 2, 3, 7, 8 do not need it |
| Shopify approval for customer addresses denied | Low | Medium | Customer dots fall back to city level |
