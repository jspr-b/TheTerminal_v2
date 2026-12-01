---
id: research-analysis
aliases:
  - analysis
  - deep-dive
  - technical-analysis
description: Template for deep-dive analysis documents on specific topics
research_type: analysis
---

# Analysis: where The Terminal stands (2026-11-27, commit 5237871)

**Phase:** 002_RESEARCH | **Status:** Complete | **Date:** 2026-11-27

Method: every claim below was checked in the code or git log, not in task frontmatter.
Festival status today: SM0001 0/67 tasks ticked, KF0001 6/98. Both undercount the code.

## 1. Built and tested (on demo data)

| Area | What exists | Evidence |
|---|---|---|
| Backend service | FastAPI, login by Supabase JWT, merchant membership on every route, OntologyService | backend_v2/app/main.py (25 routes), ontology.py |
| Database | 6 migrations incl. row-level security and 10 tables for later apps | db/migrations/001-006 |
| Isolation | Every merchant table and route has an isolation test | tests/test_isolation.py (15 tests) |
| Test suite | 416 passed, 2 skipped | run_on_plain_postgres.sh, 2026-11-27 |
| Shopify via Nango | Sync functions and importer for locations, products, inventory levels, customers, orders | nango-integrations/shopify-cc/syncs/*.ts, app/importer.py MODELS |
| Kumo | Hosted client, local open-weights client, 0.1/0.5/0.9 ranges stored, Kumo-only with stale-on-failure | app/kumo.py, kumo_local.py, forecast.py |
| Command | Own /command page, 3D globe, stock per location, location card, customer dots and card, store panel, needs-attention strip | frontend/src/components/command/ |
| Products | Products world (galaxy, skyline, 3D cards), bought-together graph with time bar, track record | components/products/, shared/BasketGalaxy.tsx |
| Product page | Stock per location, sales, 14-day range, variants, bought together, sell-out (held back, untested) | app/products/[id]/page.tsx, GET /products/{id} |
| Other pages | Customers, Ads, Money, Support, Connections with locked "connect" states from the catalog | app/*/page.tsx, app/catalog.py |
| GPU path | gpu_worker container for Forecast/Anomaly, compose file; Kumo-TS runs on the Mac (MPS) | gpu_worker/, ~/kumo-ts |

So SM0001 sequences 01, 02, 06, 07, 08, 09 are built in substance; 05 (owner connects the dev store) and the
real-import run are not verified in this research.

## 2. Built but never run for real

| Item | Why it is not proven | Blocked by |
|---|---|---|
| Hosted Kumo from the app | No NVIDIA_API_KEY in backend_v2/.env | Owner (new key) |
| Real Shopify data in the app | Only the demo seed and a dev store; no pilot store | Owner (pilot store) |
| Sell-out risk | Built, held back until its backtest passes (tested=false) | Backtest + pilot |
| #7 Tabular retest | Script and pass rule ready (experiments/kumo_test) | API key |
| Kumo Forecast / Anomaly | One run on made-up data: Forecast lost to "repeat last 14 days" (11.6% vs 6.4% WAPE); Anomaly caught the refund spike, not the order stop cleanly | Licence (D008) + real data |

## 3. Not built

| Gap | What was searched | Festival task that owns it today |
|---|---|---|
| Scheduled forecast refresh | No scheduler in backend_v2/app (forecasts only via POST /forecasts) | KF0001 03_local_kumo/03_scheduled_runs |
| Refunds, fulfillments, checkouts import | Tables exist (migration 005); importer and Nango syncs cover only 5 models | KF0001 07/01, 08/01 |
| Backtest tool and claims register | No unified tool in experiments/ | KF0001 04_backtest_tool |
| Per-day forecasts (14 steps) | Kumo gives one 14-day range; the time bar divides it by 14 | KF0001 05_daily_demand |
| Returns, delays, customer predictions | Catalog entries only (built=False) | KF0001 08, 09, 10 |
| Kumo rate limits, retries, cost per store | No retry/429 handling in app/kumo.py | none |
| Deployment | No backend Dockerfile, no hosting config, no CI workflow | none |
| Monitoring and alerting | Python logging only; no error tracking, no uptime check | none |
| Shopify data-protection | No mandatory privacy webhooks (customer data request, customer redact, shop redact); protected customer data approval not requested | none |
| Frontend tests | No test runner in frontend/package.json | none |
| Production build check | Not run since the bought-together port (owner: not needed yet) | SM0001 REA audit gate |
| Real session in the frontend | Pages call the API with NEXT_PUBLIC_DEV_TOKEN | seam with the onboarding festival |
