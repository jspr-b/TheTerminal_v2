# Festival Overview: Product production-ready

## Problem Statement

**Current State:** The app is built far beyond what the festivals say (SM0001 shows 0 of 67 tasks, KF0001 6 of 98, while most of SM0001 is in the code). It runs only on made-up demo data, hosted Kumo has never been called from the app (no API key yet), forecasts only run when triggered by hand, and there is no deployment, CI, monitoring or Shopify compliance work.

**Desired State:** A clear picture of what is done, a written definition of the production-ready product, and one ordered plan from here to there.

**Why This Matters:** Without it, work keeps going to new visuals while the things a real merchant needs (real data, real Kumo, refreshing, honest claims, uptime) stay open.

## Scope

### In Scope

- The merchant-facing product: Command, Products, product page, Customers, and the locked Ads / Money / Support / Connections pages
- Backend, data imports, Kumo runs, scheduled refresh, backtests and claims
- Running in production: hosting, CI, monitoring, secrets, backups, Shopify data-protection rules

### Out of Scope

- Onboarding: sign-up and login screens, Shopify app install and OAuth, connecting a store in Nango, consent screens, billing and plans, the first-import progress screen. Only the seam is in scope: the product must accept a real merchant session instead of the dev token.
- New integrations (ads, payments, support): they have their own steps in PLAN.md
- Kumo Forecast and Anomaly in production (research-only until NVIDIA confirms the licence, D008)

## Planned Phases

### 001_INGEST
Collect the owner's request and every existing plan.

### 002_RESEARCH
Check progress against the code, define production-ready, list the gaps.

### 003_SYNTHESIZE
Owner decisions and an ordered implementation plan.

## Notes

Research done 2026-11-27 against commit 5237871. Demo data only; nothing here measures accuracy on a real store.
