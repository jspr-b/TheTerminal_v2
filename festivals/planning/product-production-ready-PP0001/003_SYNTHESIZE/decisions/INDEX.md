# Decisions for the owner

| ID | Question | Proposal | Status |
|----|----------|----------|--------|
| D-PP1 | v1 scope: Shopify-only pages (Command, Products, product page, Customers) with Ads/Money/Support as locked previews? | Yes | open |
| D-PP2 | Which predictions ship in v1? | #1 demand for sure; #3 sell-out, #6 return rate, #9 next purchase, #10 return visit each only after its backtest passes | open |
| D-PP3 | Hosting | Supabase (Postgres + auth, already used) + one container host for the API (e.g. Fly.io or Railway) + Vercel for Next.js | open |
| D-PP4 | Refresh rhythm and stale age | Nightly Kumo run per store; stale after 48 h; Shopify sync every hour | open |
| D-PP5 | Pilot store | One real store, a year or more of sales, owner confirms data may go to NVIDIA | open (PLAN.md step 2) |
