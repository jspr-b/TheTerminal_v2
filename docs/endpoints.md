# Endpoints per page and route (checklist)

Tick a box when the endpoint exists in `backend_v2` **and** a page uses it.
`[x]` = built in `backend_v2/app/main.py` today · `[ ]` = to build.
All reads are `GET /merchants/{m}/…`. Writes only start work (no advice, no action buttons).

Sources: **Shopify** (exact data via Nango) · **Our math** (counted by us from Shopify or from saved Kumo runs) · **Kumo Relational** (hosted NVIDIA API) · **Kumo Forecast / Anomaly** (GPU worker, research-only, D008).
Rules: Kumo looks ahead 1–14 days, never more. Per-customer predictions are never added up into totals. Bands, not percentages. `min_count` 5.

---

## Shared

| ✓ | Endpoint | Used by | Source |
|---|---|---|---|
| [x] | `GET /health` | ops | – |
| [x] | `GET /me/merchants` | app shell | – |
| [x] | `GET /merchants/{m}/pages/{page}` | every page (fresh / stale / too few / not connected) | Our math |
| [x] | `GET /merchants/{m}/data-source` | every page (demo or live) | – |
| [x] | `GET /merchants/{m}/imports` | Connections, banners | Shopify |
| [x] | `POST /merchants/{m}/integrations/{iid}/import` | Connections | Shopify via Nango |

## Onboarding · `/start`

| ✓ | Endpoint | Source |
|---|---|---|
| [x] | `POST /onboarding/session` | Nango |
| [x] | `POST /onboarding/complete` | Nango |
| [x] | `GET /merchants/{m}/onboarding-status` | – |
| [x] | `PUT /merchants/{m}/kumo-consent` (D016: real data to NVIDIA only after the owner confirms) | – |

## Command · `/command` (`/` redirects here)

| ✓ | Endpoint | Shows | Source |
|---|---|---|---|
| [x] | `GET /command` | locations, stock, 14-day ranges | Shopify + Kumo Relational |
| [x] | `GET /command/summary` | "Your store" numbers | Shopify |
| [x] | `GET /orders/cities` | order cities, last 14 days | Shopify |
| [x] | `GET /customers/dots` | green customer dots (address level, never sent to NVIDIA) | Shopify |
| [x] | `GET /customers/city?city=&country=` | customer panel | Shopify |
| [x] | `GET /locations` | locations | Shopify |
| [x] | `POST /forecasts/store-totals` | next 14 days, store level | Kumo Forecast (503 until `KUMO_GPU_URL`) |
| [x] | `POST /anomalies` | unusual days on the globe | Kumo Anomaly (503 until `KUMO_GPU_URL`) |
| [ ] | `GET /anomalies` | read the results of the run above | Kumo Anomaly |

## Products · `/products`, `/products?view=&focus=`, `/products/{handle}?view=`

| ✓ | Endpoint | Shows | Source |
|---|---|---|---|
| [x] | `GET /products` | product list | Shopify |
| [x] | `GET /products/overview` | world: galaxy, skyline, cards | Shopify + Kumo Relational |
| [x] | `GET /products/pairs` | bought together | Our math |
| [x] | `GET /products/track-record` | Kumo's last ranges vs what sold | Our math |
| [x] | `GET /products/{pid}` | product page | Shopify + Kumo Relational |
| [x] | `POST /forecasts` | 14-day demand range per product | Kumo Relational |
| [ ] | `GET /products/{pid}` → `next` | what customers buy next | Kumo Relational (ranking, test on hosted API) |
| [ ] | `GET /products/{pid}` → `returns` | units likely to come back | Kumo Relational (needs refund sync) |
| [ ] | product sold unusually | badge on product | Kumo Anomaly |
| [ ] | `/products/{handle}` URLs | handle column + importer change | Shopify |

## People · `/customers` (was Customers)

Full spec per section (fields, Kumo tasks K1–K8, F1, A1): `docs/people-panels.md`.

Frontend routes (query string, see `docs/routing.md`):

| URL | What you see |
|---|---|
| `/customers` | Funnel, Repeat orders |
| `/customers?theme=spend\|range\|first90\|leads` | other funnel themes |
| `/customers?theme=repeat&step=3&tab=overview\|return\|products\|customers\|why` | zoomed step + panel |
| `/customers?view=globe` | Globe |
| `/customers?view=globe&country=DE&tab=overview\|return\|products\|customers\|why` | zoomed country + panel |
| any of the above `&from=all\|12m\|6m&days=1…14` | start window, Kumo look-ahead |

Reads. Every item on screen, mapped to these, is in `docs/people-panels.md`:

| ✓ | Endpoint | Shows | Source |
|---|---|---|---|
| [x] | `GET /people/funnel?theme=&from=` | Funnel: hero, 3D steps (reached, went on, usual days, likely per day 1–14), theme cards | Shopify · Kumo Relational |
| [x] | `GET /people/globe?from=` | Globe: hero, country pillars and cards (customers, came back, likely per day 1–14) | Shopify · Kumo Relational |
| [x] | `GET /people/steps/{theme}/{step}/{tab}?from=&days=` | Step panel, one tab | per section |
| [x] | `GET /people/countries/{iso}/{tab}?from=&days=` | Country panel, one tab | per section |
| [x] | `GET /people/countries/{iso}/dots?from=&days=` | One dot per customer at the shipping address (green = likely within N days) | Shopify · Kumo Relational |
| [x] | `GET /customers/{customer_id}` | Customer card on a dot click (same as Command) | Shopify · Kumo |
| [x] | `GET /customers/regions` | old Customers page (no longer shown) | Shopify |

Dropped: `/people/funnel/step`, `/people/country/{iso}`, `/people/customers`, `/people/products`, `/people/panel`, `…/sections/{section}`. The per-tab routes above replace them.


Panel tabs (no separate Kumo tab; every section carries its model label):

| Tab | Funnel step | Country |
|---|---|---|
| Overview | likely within N days, no order expected, likely next step, went on; chance bands; waiting time; typical customer | likely within N days, no order expected, came back, one order only; cities; regions; chance bands; typical customer |
| Return | when, how many per day, discount next order, changes, unusual | first-timers, when, how many per day, last 14 vs 14 before, how far, weekday/hour, months, discount next order, changes, unusual |
| Products | bought, next products, same order, items, returns | same |
| Customers | top customers, spend, discount last order, countries | top customers, spend, discount last order, new and returning |
| Why | Kumo's reasons, track record | same |

Sections (inside the per-tab routes; status per section in `docs/people-panels.md`):

| ✓ | Section | How it runs | Source | Blocked by |
|---|---|---|---|---|
| [ ] | Likely to order within N days | yes/no task per customer, windows 1…14 days | Kumo Relational | – |
| [ ] | When will they order (per day) | same tasks, counted per day | Kumo Relational | – |
| [ ] | Regulars, no order expected within 14 days | same tasks, regulars with a low chance | Kumo Relational | hidden until it passes a backtest (pages.md) |
| [ ] | Likely to reach the next step | yes/no task with the step's condition | Kumo Relational | – |
| [ ] | What will they buy | ranking of next products per customer | Kumo Relational | ranking not tested on the hosted API |
| [ ] | Try a product they never bought | next products minus purchase history | Our math on Kumo | ranking above |
| [ ] | Often in the same order | co-occurrence in real orders | Our math | – |
| [ ] | Spend within N days (low / medium / high) | regression per customer, banded by us | Kumo Relational | – |
| [ ] | Where are the likely buyers (cities) | chance per customer, counted per ship-to city | Kumo Relational + Our math | – |
| [ ] | Which orders may come back | yes/no task per order, refunded within 14 days | Kumo Relational | Shopify refund sync |
| [ ] | How many orders, day by day | time series on the group's own daily orders | Kumo Forecast | GPU worker, D008 |
| [ ] | Anything unusual lately | group's daily orders | Kumo Anomaly | GPU worker, D008 |
| [ ] | Who changed this week | this week's run vs last week's | Our math | saved Kumo runs |
| [ ] | How right was Kumo last time | call 14 days ago vs what happened | Our math | saved Kumo runs |
| [ ] | Why Kumo thinks so | Kumo's reasons per prediction | Kumo explain | not checked on the hosted API |

Writes:

| ✓ | Endpoint | Does | Source |
|---|---|---|---|
| [ ] | `POST /kumo/people` | customer tasks: order within 1…14 days, spend within N days, next products | Kumo Relational |
| [ ] | `POST /kumo/returns` | refund within 14 days per order | Kumo Relational |
| [ ] | `POST /forecasts/groups` | daily orders per funnel step and country | Kumo Forecast |
| [ ] | `POST /anomalies/groups` | unusual days per funnel step and country | Kumo Anomaly |

Added to the panels (2 Dec, ★ = in the mockup now):

| ✓ | ★ | Panel | Section | How it runs | Source | Blocked by |
|---|---|---|---|---|---|---|
| [ ] | ★ | Step · Overview | How long since their last order (0–14 / 15–60 / 60+ days) | count | Shopify | – |
| [ ] | ★ | Step · Overview | Time to the next step as a range ("48 days, between 12 and 130") | 10th–90th of real gaps | Our math | – |
| [ ] | ★ | Step · Overview + Kumo | Discount code on last order; likely to use one on the next order within 14 days | count + yes/no task | Shopify + Kumo Relational | discount codes in the import |
| [ ] | ★ | Step · Kumo | Items in the next order within N days (low / medium / high) | regression per customer, banded | Kumo Relational | – |
| [ ] | | Step · Overview | What brought them in (first-order products, stuck vs went on) | count | Shopify | – |
| [ ] | | Step · Overview | Where they came from (online store, POS, social, referral) | count | Shopify `source_name`, `referring_site` | importer fields |
| [ ] | | Step · Kumo | Likely next product type | one-of-several task per customer | Kumo Relational | test on hosted API |
| [ ] | | Step · Kumo | Abandoned checkouts likely to complete within 14 days | yes/no task per checkout | Kumo Relational | checkout sync |
| [ ] | | Step · Overview | Late or slow deliveries among these customers | count | Shopify fulfillments | importer fields |
| [ ] | | Step · Overview | Refunded before | count | Shopify | refund sync |
| [ ] | ★ | Country · Kumo | First-time buyers likely to order a 2nd time within N days | yes/no task, one-order customers | Kumo Relational | – |
| [ ] | ★ | Country · Overview | When this country orders (weekday, hour) | count | Shopify | local time needs customer timezone or address |
| [ ] | ★ | Country · Kumo | Likely buyers per region (province or state) | chance per customer, counted per province | Kumo Relational + Our math | ship-to province in the import |
| [ ] | ★ | Country · Overview | Last 14 days vs the 14 before (new, returning customers) | count | Shopify | – |
| [ ] | | Country · Overview | Delivery to this country (usual days as a range, late shipments) | count | Shopify fulfillments | importer fields |
| [ ] | | Country · Overview + Kumo | Usual order in local currency; spend band within N days | count + regression | Shopify Markets + Kumo Relational | currency in the import |
| [ ] | | Country · Overview + Kumo | Discount share; refunds and return risk | count + yes/no task | Shopify + Kumo Relational | refund sync |
| [ ] | | Country · Kumo | Likely next products vs stock at the shipping location (top of the range) | Kumo range vs stock | Kumo Relational | per-location data via Nango |
| [ ] | | Country · Kumo | Daily orders for the country, next 14 days | time series | Kumo Forecast | GPU worker, D008 |

Dropped: "looks like your best customers" (needs Kumo embeddings; not offered by the hosted API as far as we know).

## Orders · `/orders` (new, mockup first)

| ✓ | Endpoint | Shows | Source |
|---|---|---|---|
| [ ] | `GET /orders?from=&to=` | recent orders | Shopify |
| [ ] | `GET /orders/{order_id}` | order card with return risk | Shopify + Kumo Relational |
| [ ] | `GET /orders/returns` | orders likely to come back | Kumo Relational (needs refund sync) |
| [ ] | `GET /orders/anomalies` | unusual refund days | Kumo Anomaly |

## Cash · `/money` (was Money, mockup first)

| ✓ | Endpoint | Shows | Source |
|---|---|---|---|
| [ ] | `GET /cash` | money in per day, last weeks | Shopify (+ Stripe/PayPal) |
| [ ] | `GET /cash/forecast` | money in per day, next 14 days (range) | Kumo Forecast |
| [ ] | `GET /cash/anomalies` | unusual sales days | Kumo Anomaly |

## Connections · `/connections`

| ✓ | Endpoint | Source |
|---|---|---|
| [x] | `GET /connections` (apps, last sync, last Kumo run) | Nango |

## Parked · `/ads`, `/support`

No endpoints until Google/Meta/TikTok or Gorgias are connected (pages.md).
