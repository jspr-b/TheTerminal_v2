# Customers page (`/customers`): everything on screen, and where it comes from

Checked against the running page on 7 Dec 2026 (UCI demo shop). One row per thing the merchant sees:

- **On screen:** the exact words on the page.
- **Means:** one plain sentence.
- **From:** endpoint and field.
- **Source:** the chip next to it.
- **Status:**
  - **Live:** real shop data, works today.
  - **Kumo:** needs a Kumo run. Locally it shows sample numbers, marked "sample", but only when `PEOPLE_SAMPLE_KUMO=1`. In production it says "Kumo has not run this yet".
  - **Blocked:** what is still missing.

Related: routes in `docs/routing.md`, the checklist in `docs/endpoints.md`, the mockup in `docs/mockups/people-v2.html`.

---

## 1. The endpoints (6)

| # | Endpoint | Feeds | Speed (UCI, 5,852 customers) |
|---|---|---|---|
| E1 | `GET /merchants/{m}/people/funnel?theme=&from=` | Funnel view: hero, 3D steps, theme cards | 0.4 s first, then ≈ 0.04 s |
| E2 | `GET /merchants/{m}/people/globe?from=` | Globe view: hero, country columns, country cards | ≈ 0.01 s |
| E3 | `GET /merchants/{m}/people/steps/{theme}/{step}/{tab}?from=&days=` | Step panel, one tab | ≈ 0.01 s |
| E4 | `GET /merchants/{m}/people/countries/{iso}/{tab}?from=&days=` | Country panel, one tab | ≈ 0.01 s |
| E5 | `GET /merchants/{m}/people/countries/{iso}/dots?from=&days=` | Customer dots when a country is open | ≈ 0.01 s |
| E6 | `GET /merchants/{m}/customers/{customer_id}` | Customer card (the same card as on Command) | as on Command |

Plus one static file, `/people/world-110m.json`. It holds the country centres used to place the columns.

**Parameters**

| Param | Values | Default | Means |
|---|---|---|---|
| `theme` | `repeat`, `spend`, `range`, `first90` | `repeat` | Which funnel |
| `from` | `all`, `12m`, `6m` | `all` | Only customers whose first order is in this window ("Customers who started") |
| `days` | `1`–`14` | `14` | How far Kumo looks ahead (the slider). Anything else returns `422`. Never more than 14 |
| `tab` | `overview`, `return`, `products`, `customers`, `why` | — | The panel tab |

**Each panel section comes back as**

```json
{ "key": "when", "source": "kumo_relational", "state": "ready", "needs": null, "sample": true, "data": { } }
```

- `state`:
  - `ready`
  - `not_run`: Kumo has not run. The page says "Kumo has not run this yet".
  - `no_data`: this shop's orders lack the field, e.g. discount codes in UCI.
  - `empty`: too few to show.
- `needs`: what is still missing. `gpu` = Kumo's GPU worker (D008); `saved_runs` = two saved Kumo runs; `refund_sync` = refunds from Shopify; `explain_check` = Kumo's reasons not yet checked on the hosted API.
- `sample`: `true` when the numbers are the local Kumo sample.

**Speed.** The shop's customers and orders are read once, in parallel, and kept in memory. This happens when the server starts, so the first visit doesn't wait. The cache refreshes in the background every 10 minutes while the page keeps showing the previous numbers. The slider never calls Kumo: every answer carries all 14 days.

**Rules these follow (CLAUDE.md)**
- Groups under 5 customers are hidden.
- Chances are high, medium or low, never percentages.
- Nothing looks further than 14 days.
- Customer ids only, never names.
- Addresses stay on the merchant's own map and never go to NVIDIA.

---

## 2. Funnel view

### Top of the page

| On screen | Means | From | Source | Status |
|---|---|---|---|---|
| "**4,234** of 5,852 came back for a 2nd order." | How many customers reached the funnel's second step | E1 `steps[1].reached`, `steps[0].reached`, `hero` | shop | Live |
| "**1,187** customers are likely to order in the next 14 days." | Customers in this funnel with a high chance of ordering within the slider's days. A head count, not a sum of predictions | E1 `steps[].likely_by_day[days-1]` | Kumo Relational | Kumo |
| Tile "Customers in this funnel" | Everyone who started, in the chosen window | E1 `steps[0].reached` | shop | Live |
| Tile "Reached 2 orders" | Everyone who got to step 2 | E1 `steps[1].reached` | shop | Live |
| Tile "Step where most stopped" | The step the most customers never got past | E1 `steps[].stuck` | shop | Live |
| Tile "Likely to order in the next N days · Kumo" | Same number as in the sentence | E1 | Kumo Relational | Kumo |

### The 3D funnel (one ring per step)

| On screen | Means | From | Status |
|---|---|---|---|
| "**2 orders · 4,234 customers**" | Customers who got to this step | E1 `steps[i].label`, `reached` | Live |
| "3,289 went on to 3 orders · usually 48 days later" | How many reached the next step, and the middle gap in days between the two orders | E1 `went`, `days` | Live |
| "81 of the 945 who stopped here likely to order in 14 days" | Of the customers who stopped at this step, how many Kumo expects to order soon | E1 `likely_by_day`, `stuck` | Kumo |
| Points inside the ring | The customers who stopped there, coloured by Kumo's chance | E1 `bands` | Kumo |

You can turn the funnel a little to the side or from above, but never upside down or behind it. Four seconds after you let go it eases back to the front.

### Theme cards (bottom)

| Card | Its question | Number on the card | From | Status |
|---|---|---|---|---|
| Repeat orders | Do customers keep ordering? | "4,234 of 5,852 came back for a 2nd order" | E1 `themes[]` | Live |
| Spend | How much do customers grow into? | "4,818 of 5,852 spent £250 or more" | E1 `themes[]` | Live |
| Product range | Do customers try more of your range? | "5,538 of 5,852 bought 5 or more different products" | E1 `themes[]` | Live |
| First 90 days | How fast do new customers come back? | "1,185 of 5,266 made a 2nd order within 30 days" | E1 `themes[]` | Live |
| Visitors to customers | How do visitors become customers? | "Needs visit and checkout data" | — | Blocked: storefront visits and checkouts (via Nango) |

---

## 3. Step panel (click a ring)

Header: the step name, then "*N* customers stopped at this step · *funnel name*".

### Overview tab

| On screen | Means | From | Source | Status |
|---|---|---|---|---|
| Tile "customers likely to order in the next N days", "of *X* at this step" | Of the people who stopped here, how many Kumo expects to order within the slider's days | E1 `likely_by_day` | Kumo Relational | Kumo |
| Tile "regulars unlikely to order in the next 14 days", "of *X* regulars (2+ orders, last one 45–180 days ago)" | Regular customers Kumo does not expect back soon | E1 `quiet_regulars`, `regulars` | Kumo Relational | Kumo. Hide until it passes a backtest (pages.md) |
| Tile "customers likely to reach *next step* in the next 14 days" | Who Kumo expects to take the next step | E1 `likely_next_step` | Kumo Relational | Kumo |
| Tile "customers went on to *next step*", "of *X* · usually after *N* days" | Who already took the next step | E1 `went`, `days` | shop | Live |
| **Chance to order in the next 14 days**: bar of high chance / medium / low | Everyone in the group, split by Kumo's chance | E3 `bands` | Kumo Relational | Kumo |
| **Last order**: 0–14 / 15–60 / 60+ days ago | How long ago they last ordered | E3 `wait` | shop | Live |
| **Typical customer (middle value)**: orders, spent in total, days since last order, customers in this group | The middle customer of the group | E3 `typ` | shop | Live |

### Return tab

| On screen | Means | From | Source | Status |
|---|---|---|---|---|
| **Day they're likely to order**: "Customers expected to order, per day", 14 bars, the first *N* highlighted | On which day the likely buyers are expected to order | E3 `when.by_day` | Kumo Relational | Kumo |
| **Expected orders per day**: line with a range, "orders tomorrow (low–high)", "orders on *day*, the busiest day" | Orders for this whole group per day, as a median with a 10–90 range | E3 `fc.days[]` | Kumo Forecast | Blocked: GPU worker (D008) |
| **Discount codes**: "customers likely to use a code in the next 14 days", "customers used a code last time" | Who will probably use a code | E3 `disc` | Kumo Relational | Blocked: UCI has no codes; real shops need `discount_codes` in the importer |
| **Change since last week**: "customers more likely to order" / "less likely" | Compares this week's Kumo run with last week's | E3 `move` | Our math | Blocked: two saved Kumo runs |
| **Unusual day**: "*N* orders on *day*", "*low–high* orders on a normal day like it" | A day in the last 60 days that was far off normal | E3 `odd` | Kumo Anomaly | Blocked: GPU worker (D008) |

### Products tab

| On screen | Means | From | Source | Status |
|---|---|---|---|---|
| **Most bought products**: "units bought, all time" | What this group bought most | E3 `bought` | shop | Live |
| **Likely next products**: "customers likely to buy it" | Each likely buyer's most likely next product, counted per product | E3 `what` | Kumo Relational | Kumo. Ranking not yet tested on the hosted API |
| **Bought together, last 12 months**: "orders with both" | Product pairs that often sit in one order | E3 `pairs` | Our math | Live |
| **Size of their next order**: under 12 / 12–59 / 60+ items | Likely buyers, split by how many items their next order will have | E3 `items` | Kumo Relational | Kumo |
| **Possible returns, next 14 days**: "customers with an order that may be returned", "most likely product to come back" | Recent orders Kumo thinks may be returned | E3 `ret` | Kumo Relational | Blocked: refunds from Shopify |

### Customers tab

| On screen | Means | From | Source | Status |
|---|---|---|---|---|
| **Top customers by spend**: "Customer 8F2F14 · country · chance", "2 orders · £…", "next order in ~2 days" | The 8 biggest spenders here, with Kumo's chance and expected next order. Codes only, no names | E3 `top` | shop + Kumo Relational | Live (order facts) · Kumo (chance, next order) |
| **What likely buyers will spend, next 14 days**: under £150 / £150–£600 / over £600 | Likely buyers, split by expected spend. Counted per customer, never added up | E3 `spend` | Kumo Relational | Kumo |
| **Discount on last order**: "customers used a code" / "did not" | Did their last order use a code | E3 `discl` | shop | Live. UCI has none, so it says "This shop's orders have no discount codes" |
| **Countries**: customers per country | Where this group lives | E3 `ctry` | shop | Live |

### Why tab

| On screen | Means | From | Source | Status |
|---|---|---|---|---|
| **Why Kumo expects orders**: ▲/▼ reasons such as "Orders about every 60 days", with a weight dot | The strongest reasons behind Kumo's chances for this group | E3 `why` | Kumo explain | Blocked: check that the hosted API returns reasons |
| **Last prediction vs what happened**: "*X* of *Y* customers Kumo expected to order did order", "*Z* ordered although Kumo didn't expect it" | Kumo's track record for this group | E3 `check` | Our math | Blocked: saved Kumo runs |

---

## 4. Globe view

The globe is the Command globe:
- the same map style, darkening, thin rim, zoom limits and slow sway (`components/shared/terminalGlobe.ts`);
- the same space background with faint stars (the funnel uses the same background), but tilted in the overview so the country columns stand up;
- the same customer dots and hover/click rules as Command.

### Top of the page

| On screen | Means | From | Source | Status |
|---|---|---|---|---|
| "**1,184** customers are likely to order in the next 14 days: **1,082** in United Kingdom, **102** abroad, most in Germany." | Likely buyers by country, summed as a head count | E2 `countries[].likely_by_day` | Kumo Relational | Kumo |
| Without Kumo: "Customers in **22** countries; **United Kingdom** has the most (5,334)." | — | E2 | shop | Live |
| Tile "Countries with customers" | Countries with at least 5 customers | E2 `countries.length` | shop | Live |
| Tile "Customers outside *home country*" | — | E2 | shop | Live |
| Tile "Likely to order in the next N days · Kumo" | Same as in the sentence | E2 | Kumo Relational | Kumo |

### Country columns (overview)

The overview tilts the globe (pitch 50°). Each country is a real 3D column standing on it, a Mapbox `fill-extrusion` sized in metres, so it grows and shrinks with the zoom like the map. Opening a country turns the view flat again for the dots, as on Command.

| On screen | Means | From | Status |
|---|---|---|---|
| Column height | Customers in that country. Height grows with √(customers ÷ the biggest country's customers) | E2 `customers` | Live |
| Violet top | The share likely to order within the slider's days | E2 `likely_by_day` | Kumo |
| Blue glow on the ground | Marks where each column stands (no data) | — | — |
| Ring spreading from the foot | The country has regulars Kumo doesn't expect back within 14 days | E2 `quiet_regulars` | Kumo |
| Label floating above the top: "**Germany** / 107 customers / 29 likely to order in 14 days" | Shown for the 3 biggest countries and the top country abroad; the others when you hover their column | E2 | Live / Kumo |
| Hover a column | It lights up and shows its label; the globe stops moving | — | — |
| Click a column | Opens that country (same as its card) | — | — |
| Country cards: "107 customers · 84 ordered again / 29 likely to order in 14 days" | — | E2 `customers`, `came_back`, `likely_by_day` | Live / Kumo |

### A country opened (click a column or a card)

The columns go away and the view turns flat. The map flies to where that country's customers live: the middle 90%, so one far-away address doesn't shrink the view.

| On screen | Means | From | Status |
|---|---|---|---|
| **Green dot** | One customer at their shipping address, likely to order within the slider's days | E5 `dots[].likely` | Kumo |
| **Blue-grey dot** | One customer at their shipping address, the rest | E5 `dots[]` | Live |
| Hover: "Customer 4174F9 · 29 orders · Nörten-Hardenberg", "Likely to order in ~7 days", "Click for the customer card →" | Who that dot is | E5 `code`, `orders`, `city`, `next_day` | Live / Kumo |
| Hover over several dots: "*N* customers · city", "Click to zoom in on them →" | Several addresses under the pointer. A click zooms in rather than guessing one, as on Command | E5 | Live |
| Click: the customer card in the panel, "← Germany" to go back | Command's card: orders, spend, what they buy, shipping addresses | E6 | Live |
| City labels: "**London** / 53 likely to order" | The 5 cities with the most likely buyers | E4 `where` | Kumo |

Dot fields (E5): `id`, `code`, `lat`, `lng`, `city`, `orders`, `last_order`, `likely`, `next_day`. They are only for the merchant's own map and are never sent to NVIDIA.

---

## 5. Country panel

Header: the country, then "*N* customers". The tabs match the step panel, except for these:

| Tab | On screen | Means | From | Source | Status |
|---|---|---|---|---|---|
| Overview | Tile "customers likely to order in the next N days", "of *X* in *country*" | — | E2 | Kumo Relational | Kumo |
| Overview | Tile "regulars unlikely to order in the next 14 days" | as on the step panel | E2 | Kumo Relational | Kumo |
| Overview | Tiles "customers ordered again" / "customers ordered once", "of *X* in *country*" | 2+ orders vs exactly 1 | E2 `came_back`, `one_order` | shop | Live |
| Overview | **Likely buyers by city** | Likely buyers counted per shipping city | E4 `where` | Kumo Relational | Kumo |
| Overview | **Likely buyers by region** | The same, per region (England, Scotland, …) | E4 `region` | Kumo Relational | Kumo. Hidden when the orders carry no region |
| Return | **First-time buyers**: "likely to order a 2nd time in the next N days", "customers with one order" | One-order customers Kumo expects back | E4 `first` | Kumo Relational | Kumo |
| Return | **Last 14 days vs the 14 before**: "42 vs 75 new customers", "747 vs 815 returning customers" | New = first order in that window; returning = ordered before | E4 `cmp` | shop | Live |
| Return | **Customers by number of orders**: 1+, 2+, 3+, 5+, 10+, 20+ | How many customers got to each order count | E4 `far` | shop | Live |
| Return | **When they order**: "Orders per weekday, last 12 months", "Orders per hour of the day" | — | E4 `wk` | shop | Live. The hour is the shop's clock; the customer's own time zone isn't imported yet |
| Return | **Orders per month, last 12 months** | — | E4 `months` | shop | Live |
| Customers | **New and returning**: "new in the last 90 days", "ordered again" | Replaces "Countries" | E4 `base` | shop | Live |

---

## 6. Clarity check (7 Dec)

**Changed after checking every item on the live page:**

| Was | Now | Why |
|---|---|---|
| "Day they're likely to order": bars without numbers | Adds "Customers expected to order, per day · peak *N*" | It wasn't clear what the bars counted |
| "When they order": two unlabelled bar rows | "Orders per weekday, last 12 months" / "Orders per hour of the day" | Same |
| "Orders customers reached" | "Customers by number of orders" | The old title was unclear |
| "Typical customer": "3.0 orders" | "Typical customer (middle value)": "3 orders" | Whole numbers; "typical" is a middle value |
| "Most bought products": "units" | "units bought, all time" | No time span was given |
| "Likely next products": "customers" | "customers likely to buy it" | It wasn't clear who the customers were |
| "Bought together": "orders" | "Bought together, last 12 months": "orders with both" | The window and the count weren't clear |
| "Order size, next 14 days" | "Size of their next order" | Plainer |
| "Spend per customer, next 14 days" | "What likely buyers will spend, next 14 days" | It's only the likely buyers |
| "Top customers" | "Top customers by spend" | Said how they're ranked |
| Chance bar "81 high" | "81 high chance" | — |
| Tile "of 22 regulars" | "of 22 regulars (2+ orders, last one 45–180 days ago)" | "Regular" was never defined |
| "Change since last week" and "Last prediction vs what happened" weren't marked as sample | Now `sample: true` while the Kumo numbers are sample | Both are built on Kumo runs |

**Still open:**
1. **Bad numbers from a cancelled UCI order.** "Paper Craft, Little Birdie" shows 80,995 units, and a customer with 2 orders shows £168,472 spent. Invoice 581483 was cancelled in the original data, but the cleaned file kept the sale and dropped the cancellation. Fix: in the UCI loader. It affects "Most bought products", "Top customers by spend", Products and Command.
2. **"Regulars unlikely to order" should stay hidden until it passes a backtest** (pages.md). It is visible now because of the local sample.
3. **"Likely buyers by region"** only appears where orders carry a region. Real shops need the province from Shopify.
4. **Hour of day** uses the shop's clock until the customer time zone is imported.

---

## 7. The Kumo tasks behind the numbers

They follow the existing pattern in `backend_v2/app/kumo.py`:
- labels are computed at past anchors, predictions at today;
- one run per shop per day, cached;
- the page only reads saved results.

| Code | What Kumo learns per customer (from history) | Used by | Model |
|---|---|---|---|
| K1 | Ordered within 14 days? (yes/no) | chance bands, likely buyers, cities, regions, dots, regulars | Relational (hosted) |
| K2 | Days until the next order (capped at 15 = not within 14) | "Day they're likely to order", the slider (1–14), next order in the customer list | Relational (hosted) |
| K2b | Spend within 14 days | What likely buyers will spend | Relational (hosted) |
| K3 | Items within 14 days | Size of their next order | Relational (hosted) |
| K4 | Uses a discount code within 14 days | Discount codes | Relational (hosted) |
| K5 | Products bought within 14 days | Likely next products | Relational (ranking untested) |
| K6 | Order refunded within 14 days (per order) | Possible returns | Relational (hosted); needs refund sync |
| K7 | Reaches the funnel's next step within 14 days | "likely to reach *next step*" | Relational (hosted) |
| K8 | Kumo's own reasons per prediction | Why Kumo expects orders | Relational explain (to check) |
| F1 | The group's daily orders, 14 days, 10–50–90 | Expected orders per day | Forecast (GPU, D008) |
| A1 | The group's daily orders, last 60 days | Unusual day | Anomaly (GPU, D008) |

**Runs that fill the cache (not built yet):**
- `POST /merchants/{m}/kumo/people`: K1–K5, K7, K8
- `POST /merchants/{m}/kumo/returns`: K6
- `POST /merchants/{m}/forecasts/groups`: F1
- `POST /merchants/{m}/anomalies/groups`: A1

**Importer fields still needed (Shopify via Nango):**
- `orders.discount_codes`
- `orders.refunds`
- the ship-to `province_code`
- the customer time zone
