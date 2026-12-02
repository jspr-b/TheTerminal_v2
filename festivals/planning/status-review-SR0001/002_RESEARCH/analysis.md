---
id: research-analysis
aliases:
  - analysis
  - deep-dive
  - technical-analysis
description: Template for deep-dive analysis documents on specific topics
research_type: analysis
---

# Analysis: what exists on 2026-12-02

Festival ticks say 19 of 97 tasks. The code is further than that in places (Kumo in the app, onboarding) and behind in others (nothing runs by itself, nothing is online).

## A. Built and proven
| What | Evidence |
|---|---|
| App runs on a real shop (UCI, 4,707 products, 39,516 orders, labelled as UCI) | PB0001 seq 01 completed; commits b78cbff, f45ba5e |
| Kumo hosted by NVIDIA, with retries and a call budget | seq 02 tasks 01-02; a64a822, 325c29b |
| Kumo test on real data PASSES: real sales inside the range for 85% of products, closer than the simple guess on 224 of 320 | experiments/kumo_hosted_uci/RESULT.md; 2e74394 |
| Kumo through the app: 2,686 product predictions saved and shown on Products and the product page | kumo_runs 4 done; predictions table: 2,686 for the UCI shop (17 calls, 27 s) |
| Pages: Command globe, Products galaxy + cards, product page, Customers, Connections | frontend/src/app; d330ccc, 6924745 |
| Onboarding: /start → Connect Shopify → welcome panel, Kumo only with the owner's OK | b78aa1a; 482 backend tests incl. consent sabotage |
| Nango: Shopify connected, 5 hourly syncs (products, stock, locations, orders, customers) | nango-integrations/shopify/syncs; test store imported |
| Forecasts get "stale" when old | seq 06 task 02 completed |

## B. Built but not proven on real data
| What | Missing |
|---|---|
| Shopify "Allow" step | Only tested up to Shopify's login page; needs the owner's login |
| Test store forecasts | Test store has 0 orders, so Kumo has nothing to predict |
| Sell-out risk (sellout.py) | Needs a backtest before it may show (CLAUDE.md) |
| Ads, Money, Support pages | Pages exist but have no data source: no Ads/Stripe/Gorgias in Nango |
| Refunds | 80 rows from the UCI file; no Shopify sync for refunds yet |

## C. Not built
| What | Festival place |
|---|---|
| Quality gates of seq 02 (testing, review, iterate, commit) | PB0001 02/04-07 |
| Demo-shop extras: product types (colours), discounts, returns, order details, "simulated" labels | 03/06-09 |
| Extra apps in onboarding (Ads, Payments, Support) | 04/04 |
| Backtest tool for every prediction + claims register (docs/claims.md does not exist) | 05/01-02 |
| Scheduler: nothing runs by itself (no hourly import, no nightly Kumo) | 06/01, 06/03 |
| Full order history (read_all_orders), refunds + fulfillments syncs (fulfillments table: 0 rows) | 07/01-03 |
| Shopify webhooks for live updates | 08 |
| Online: CI, container, monitoring (no Dockerfile, no .github/workflows) | 09 |
| Shopify privacy webhooks | 10/01 |
| Real sign-in session (app still uses a dev token) | 11/03 |
| Subscription, account page, privacy policy and terms | 12 |
