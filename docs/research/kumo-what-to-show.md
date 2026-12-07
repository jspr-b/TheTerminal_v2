# What to show from Kumo — research (2 Dec 2026)

Question: which Kumo results are worth showing a merchant, and in what form?
Four visual rounds were rejected: they looked good but did not tell the merchant anything they could use.

## How other products show predictions

| Product | Prediction | Where it lives | Unit the user sees | The "why" |
|---|---|---|---|---|
| Klaviyo | churn risk, next-order date, predicted CLV | on the customer profile, and as ready-made segments | a date ("expected next order"), money, a risk label | how often and how recently the customer ordered |
| Stripe Radar | payment risk | on the payment itself, as a level (normal / elevated / highest) | a level, not a chart | "Risk insights": the main factors, plus related payments |
| Google Analytics 4 | purchase and churn probability | as audiences such as "likely 7-day purchasers" | a group of people with a size | none; it is a list you can use |
| Amazon Seller Central | restock | on each inventory row | days of supply and a quantity | sales speed and lead time |
| Triple Whale / Shopify Sidekick | anomalies | a feed of short sentences | "Orders are up 23% compared with traffic" | the comparison inside the sentence |

Sources: help.klaviyo.com/hc/en-us/articles/360020919731 · docs.stripe.com/radar/reviews/risk-insights · support.google.com/analytics/answer/9805833 · Amazon Seller Central "Restock recommendation" · triplewhale.com/lighthouse

## What they all do (and our mockups did not)

1. **The prediction sits on the thing it is about.** Show it on the customer, the order, the product or the day, not on a separate "AI" screen.
2. **It is in the merchant's own unit.** Use a date, a number of days, euros or a count of people. Do not show a model output.
3. **It is a short label or one sentence,** not a shape to decode.
4. **It answers "why?" right next to the label.** Stripe shows its risk factors; Klaviyo shows order frequency.
5. **It turns into a list you can use.** "Likely buyers this week: 36 people." Clicking the number opens the people.
6. **It is compared with something.** For example usual weekdays, last week, or your stock.

## What Kumo can give us (NVIDIA docs)

- **Relational:** amounts with a range (P10–P90), yes/no chances, and rankings.
- **Relational with `EXPLAIN`:** for each item, which tables and columns pushed the prediction up or down, plus outcome groups across the training examples. This is Kumo's own "why". Rankings get no explanation. It needs a newer client and NIM than we run now (1.0.0 / 1.1.0 lack it).
- **Tabular:** one row in, a chance or an amount out. It has its own explain API (gradients and how outcomes vary).
- **Forecast:** one value per day, and needs at least 256 days of history.
- **Anomaly:** a score and a yes/no for each day.

So Kumo can supply both the label and the "why". Today we only use the label.

## What to show: the proposed list

| # | Shown on | What the merchant sees | Kumo question | Kumo's "why" |
|---|---|---|---|---|
| 1 | Product card and page | "Likely sells 110–190 in the next 14 days · you have 40" | Relational, sum of units, 14 days (we have this today) | EXPLAIN: e.g. "repeat customers", "bought with Linen Shirt" |
| 2 | Customer card | "Likely to order again in the next 14 days: high", plus their most likely next product | Relational, chance of an order in 14 days, plus a ranking | EXPLAIN: e.g. "orders every ~12 days, last order 9 days ago" |
| 3 | People page | Groups instead of charts: "Likely to order again (36)", "Slipping away (12)" | Same chance question, grouped by band | The shared reasons of each group |
| 4 | Order row | "Return risk: high" next to the order | Tabular, returned yes/no | Tabular explain: e.g. "2 sizes of the same item" |
| 5 | Home / Pulse | One sentence per unusual day: "Fri 20 Nov: orders 12, usual 28–35" | Anomaly, per day | Which series moved: orders, refunds or a product |
| 6 | Cash | "Next 14 days: likely €19k–24k in" plus a small day-by-day line | Forecast (needs 256+ days) | Weekday pattern, recent trend |

Rules: low/medium/high bands, no percentages; nothing beyond 14 days; no advice buttons; red/amber/green only for sell-out risk; product forecasts are never added up.

## What is needed before each one is real

- **1:** Real today. The "why" needs the EXPLAIN client upgrade.
- **2, 3:** A new Kumo question plus a test. The data is already in the graph.
- **4:** Return data from Shopify refunds (already imported) and a Tabular test.
- **5, 6:** The GPU host, and Forecast also needs 256+ days of history.
