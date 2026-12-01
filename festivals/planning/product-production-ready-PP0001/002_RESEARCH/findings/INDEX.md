# Research Findings

| ID | Finding | Source | Confidence |
|----|---------|--------|------------|
| F001 | Festival frontmatter undercounts: most of SM0001 is built (backend, Nango, Kumo, Command API and frontend) | git log, backend_v2/app, frontend/src | high |
| F002 | The app has never run on real Kumo: no API key | backend_v2/.env | high |
| F003 | The app has never run on a real merchant's data: no pilot store | PLAN.md step 2, demo_seed.py | high |
| F004 | Forecasts only run when triggered; nothing refreshes them | grep scheduler/cron in app/: none | high |
| F005 | Refunds, fulfillments and checkouts have tables but no import | importer.py MODELS, nango syncs | high |
| F006 | Only #1 demand is backtested (narrow pass, old UK data); #7 failed; sell-out untested | experiments/kumo_test/RESULT*.md | high |
| F007 | No deployment, CI, monitoring or frontend tests exist | repo tree, .github absent | high |
| F008 | Shopify mandatory privacy webhooks are missing; addresses on customer cards need protected customer data approval | grep webhook: none; CLAUDE.md address rule | high |
| F009 | Kumo client has no retry or rate-limit handling; cost per store unknown | app/kumo.py | medium |
| F010 | Kumo Forecast/Anomaly run on the Mac, but one made-up test did not beat a simple baseline; licence still open | ~/kumo-ts runs 2026-11-27 | medium |
| F011 | Only Relational and Tabular have a hosted NVIDIA API; Forecast and Anomaly must be self-run | docs.nvidia.com/sdgm overview | high |

## Summary

The product surface is largely built and approved; what separates it from production is proof and operations:
real Kumo, real store data, automatic refresh, backtested claims, hosting, monitoring and Shopify compliance.
Two owner actions unblock most of it: the NVIDIA key and a pilot store.
