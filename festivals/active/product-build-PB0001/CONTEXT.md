# CONTEXT: product-build PB0001

## Why
Build The Terminal to production v1 (docs/production-v1.md): real store data, real Kumo predictions, proven by backtests,
online, then sign-in and billing. Owner wants visible progress per milestone (CLAUDE.md "How we build").

## Constraints
- CLAUDE.md rules: Kumo only (hosted Relational), median + 10-90 range, nothing past 14 days, low/medium/high not %,
  no names/emails/addresses to NVIDIA, mockup and owner approval before any UI change, no heatmaps on Command.
- Every task: test first -> sabotage check -> browser check -> `fest task completed` -> commit. Tick only verified boxes,
  write Findings with evidence.
- Owner's Mac disk is nearly full: heavy work in the cloud.

## Decisions
- 2026-11-27: build order by visible milestone (M1 real UCI data ... M6 sign-in/billing); sequence number = build order.
- 2026-11-27: free UCI Online Retail II as the demo shop, labelled as UCI; no paid datasets.
- 2026-12-01: NVIDIA key in backend_v2/.env (works: Kumo Relational answered 200 on NVIDIA's sample). Tests never use it.

## Open questions
- Pilot store (D-PP5), read_all_orders request, hosting choice, billing (Stripe vs Shopify Billing).

## Handoff
- Now: 01_real_data_demo task 05 (honest labels), waiting on owner approval of the label table (UI change).
- Then: gates 06-09, demo note for M1, then 02_kumo_resilience 03_first_hosted_run (key works now: unblock it).
- Demo: `DEMO_DATA=uci sh backend_v2/scripts/dev_demo.sh` + `npm run dev` in frontend.
