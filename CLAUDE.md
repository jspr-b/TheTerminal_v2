# The Terminal

Know what will sell in the next 14 days, whether your stock will last,
and what's on its way. For Shopify merchants.

## Status
First version: Shopify through Nango, Kumo forecasts, the Command map.
The first map shows only what Shopify knows: locations, stock, deliveries out.
Later: ads, then payments, then Gorgias, one app at a time. Plan: festivals/PLAN.md
The old backend is gone. Old frontend is reference only: copy a piece in
when real data exists for it, and adapt it. Never revive it wholesale.

## Production v1 (owner, 2026-11-27; full plan: docs/production-v1.md)
- Who: Shopify store owners, small to medium shops (up to ~500 products). One login per shop.
- Way in: our own website with "Sign in with Shopify" (Shopify OAuth). No App Store listing.
- Pages: Command, Products list, product page. Ads/Money/Support/Customers pages are not in v1.
- Predictions: every Kumo endpoint on those pages, each shown only after its backtest passes.
- Customers on Command keep exact shipping addresses (needs Shopify protected customer data, level 2).
- Freshness: Shopify data live through webhooks; Kumo runs as often as its measured cost allows.
- History: all of the shop's orders, stored in our database. Needs the `read_all_orders` scope
  (Shopify approval through the Dev Dashboard → Access requests); without it Shopify gives 60 days.
- No notifications, desktop only, no team members.
- Billing: the owner wants Stripe. Shopify's rules say every public app, unlisted too, charges
  merchants acquired through Shopify via Shopify Billing. Open decision before building billing.
- Build order: Kumo first, then data, live updates, running online, pilot store; sign-in and billing last.
  Festival: festivals/active/product-build-PB0001.

## How we build (owner, 2026-11-27)
- Follow the festival strictly: `fest next`, one task at a time, no jumping between sequences.
- Every task: build → test first → sabotage check → check in the browser → `fest task completed` → commit.
  Run each sequence's testing, review, iterate and commit gates before moving on.
- Every sequence ends with something the owner can see: a short demo with a link and what changed.
- Real data from the start: the free UCI Online Retail II shop (real UK online shop, CC BY 4.0) is loaded
  as a demo merchant, marked as UCI data, never presented as a Shopify customer's numbers. Made-up data
  only for unit tests, with one exception (owner, 2026-12-01): the UCI demo shop is filled in with simulated but
  realistic fields UCI lacks (homes weighted by real town populations, small towns included; a stock engine that
  behaves like a real online shop; order details), so every page can be judged. Simulated parts are marked in the
  app, Kumo never gets them, and nothing simulated counts as proof. No paid datasets. A real Shopify store's export (pilot) replaces it when available.
- Independent sequences run in parallel with helpers; their work is checked before it is merged.
- Heavy work (model installs, large builds) runs in the cloud (Codespaces or a server), not on the
  owner's Mac: its disk is nearly full.
- No Playwright.
- Milestones, in order, each one visible:
  1. The app on real shop data (UCI)
  2. Real Kumo forecasts on the product page (needs the NVIDIA key)
  3. Data and forecasts refresh by themselves
  4. Backtests decide which predictions may be shown
  5. The app online at a real address
  6. Sign in with Shopify and the subscription

## Layout
frontend/             New Next.js app
backend_v2/           FastAPI service and database
backend_v2/db/migrations/   Schema, in order
experiments/kumo_test/      Backtests and results
festivals/            Plan and decisions

## Product rules
- Forecasts are estimates. Always show a range, never one exact number.
- Likelihoods (risk, churn, yes/no) show as low, medium or high, never an exact percent.
- Maximum horizon is 14 days.
- Too few sales: show "too few sales to predict", not a number.
- Every number on screen is data from a connected app, Kumo, or our own math. Know which.
- Exact things (totals, stock, approvals) are never predicted.
- Kumo only, no fallback model. If Kumo is down, forecasts go stale and say so.
- Command states what is happening. No recommendations about reordering or money,
  no approve or dismiss buttons, nothing is carried out from it.
- Never auto-execute. Any future action needs the merchant's approval and must be doable through Nango.
- No manual data entry. Data comes from integrations through Nango.
- Claim only the accuracy we measured, and name the data it was measured on.
  Never quote accuracy from the dev store.

## Kumo
- Hosted API, JSON tasks (not PQL). Notes: experiments/kumo_test/KUMO_NOTES.md
- Forecast = the 0.5 quantile. Range = the 0.1 to 0.9 quantiles. Kumo runs low,
  so stock decisions use the top of the range.
- Do not add product forecasts up into store totals. Kumo tested worse than
  the baseline there.
- Give Kumo only data from before the prediction date.
- Kumo is decided. Backtests inform what we claim; they do not block building (D019).
- Send no names, emails or street addresses. Kumo gets product sales only (sales_history).
- Real merchant data goes to NVIDIA only after the owner confirms (D016).
- Keys live in backend_v2/.env. Never print or commit them.

## What Kumo can predict
Ideas, by data source. Each one still needs a backtest before it ships.

### Shopify
| # | Kumo predicts | Merchant can |
|---|---|---|
| 1 | 14-day demand per product | Plan stock |
| 2 | Demand per product and location | Move stock between locations |
| 3 | Sell-out risk | Reorder in time |
| 4 | Delivery delay by lane | Change carrier or warn customers |
| 5 | Return risk per order | Check the order before shipping |
| 6 | Return rate per product | Fix sizing or listing |
| 7 | Customers likely to stop buying | Win them back |
| 9 | Next purchase, top 5 products | Recommend the right product |
| 10 | First-time buyers likely to return | Follow up with the right ones |
| 11 | Abandoned checkouts likely to come back | Skip discounts where not needed |
| 12 | Customers who only buy with a discount | Limit discount codes |

### Google, Meta, TikTok
| # | Kumo predicts | Merchant can |
|---|---|---|
| 13 | Campaign revenue over 7 days | Shift budget |
| 14 | Product demand with ad spend as a signal | Plan stock around ads |
| 15 | Demand by region | Target regions |
| 16 | Campaigns likely to miss their return target | Cut early |
| 17 | Ads about to fade (Meta, TikTok) | Replace them |
| 18 | New ads likely to win (Meta, TikTok) | Scale them early |
| 19 | Search terms likely to waste money (Google) | Exclude them |
| 20 | Products likely to sell from Shopping ads (Google) | Prioritize them |
| 21 | Best platform for each product | Choose where to advertise |
| 22 | Campaign spend over 7 days | Catch overspending |

### Gorgias
| # | Kumo predicts | Merchant can |
|---|---|---|
| 23 | Ticket volume over 14 days | Staff support |
| 24 | Products likely to cause complaints | Fix them or pause sales |
| 25 | Tickets likely to end in a refund | Handle them first |
| 26 | Tickets likely to get a low score | Escalate them |

### Stripe, PayPal
| # | Kumo predicts | Merchant can |
|---|---|---|
| 27 | Chargeback risk per order | Review before shipping |
| 28 | Disputes over 14 days | Set money aside |
| 29 | Disputes likely to be won | Fight the right ones |
| 30 | Refund amounts over 14 days | Plan cash |
| 31 | Money coming in over 14 days, with a range | Time purchases |
| 32 | Subscription payments likely to fail | Ask for a new card first |
| 33 | Subscribers likely to cancel | Offer a pause |
| 34 | Renewal revenue over 14 days | Plan cash |

### Combined apps (the strongest part)
Kumo reads linked tables, so these use several apps at once.

| # | Using | Result |
|---|---|---|
| 35 | Shopify + ads | Products about to sell out with ads still running, so pause the ads |
| 36 | All | Profit per product over 14 days after ads, refunds and disputes |
| 37 | Shopify + ads | Customer value by ad platform |
| 38 | Ads + Shopify + payments | Campaigns that bring the most returns and disputes |
| 39 | Ads + Shopify + Gorgias | Support surges after a campaign or delivery delay |
| 40 | Shopify + Gorgias + payments | Better churn prediction using tickets and failed payments |
| 41 | Shopify + payments + Gorgias | Riskiest orders, using all history |
| 42 | Payments + Shopify | Whether cash will cover the next reorder (#31 plus our math) |

## Backend
- FastAPI async, Pydantic for every request and response. Logging, no print.
- All data goes through OntologyService. Every method takes merchant_id.
- Login required on every merchant route.
- Tokens stay in Nango; we store connection ids only.
- Imports upsert on (merchant_id, source, external_id) and keep the
  platform's own timestamps.
- Schema changes are new migrations. Hosted database only on the owner's say-so.

## Frontend
- TypeScript strict, Tailwind. Inline styles only for computed values.
- All calls go through one typed API client. No raw fetch in components.
- A screen ships only when its endpoint returns real data. No demo data.
  Mockups (docs/mockups/) may use made-up numbers and must say so on screen.
- Every page: sidebar left, breadcrumb on top, content right.
  No tab bars or secondary nav.

## Map
The map is the home screen and the heart of the product.
- Import MapGL from react-map-gl/mapbox, always with ssr: false.
- No symbol layers with text-field. Use HTML markers for labels.
- First version: warehouse rounded square, fulfillment hexagon, deliveries out dotted.
- Once inbound data exists: supplier circle, and ship dashed via oceanRoute.ts (searoute-ts), air solid great-circle,
  truck dotted. All risk-coloured.
- One GeoJSON source with per-feature opacity. Each route is one continuous line.
- Progress: bright and dim halves, both split with turf from the same point.
- Corridor detection is for icons only. It never splits lines.
- Slider covers day 0-14 and must not fire a request per step.
- Demand data and order cities stay at city or region level, with the small-number rule (5).
- No heatmaps on Command (removed by the owner, Nov 2026: they did not cover the full area when zoomed in).
- Customer dots and cards may show the Shopify shipping address to the merchant (owner, 20 Nov 2026).
  Never names, emails or phones; addresses never go to NVIDIA or into logs.

## Design
- Dark theme: water #080812, land #0f0f1a, borders #2a2a3e.
- Panels: rgba(15,15,26,0.92), blur 14px, 1px border rgba(255,255,255,0.08).
- Sidebar 240px (64px collapsed), right panel 320px, bottom product drawer.
- Labels never overlap. Timeline labels line up exactly with their data.

## Tests
- Backend: cd backend_v2 && tests/run_on_plain_postgres.sh
  Full stack, when Docker has space: supabase db reset --local, then pytest.
- Tests run on a local database only.
- Isolation tests must pass. Any new table or route needs a test proving
  merchant A cannot reach merchant B.
- For a new safety test, break the code on purpose and watch it fail.
- Frontend: typecheck and build must pass.
- UI and map changes: open them in a browser and look. Passing tests are not enough.
- Report failures and skipped steps plainly.

## Working with the owner
- Short, plain answers.
- "Artifact" means a clickable mockup in the app's design.
- Mockup first for anything the owner will see, then build.
- Commit only when asked.
