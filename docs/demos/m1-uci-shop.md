# Demo 1: the app on a real shop (UCI Online Retail II)

Festival: PB0001 01_real_data_demo (milestone 1). Data: UCI Online Retail II, a real UK online shop (CC BY 4.0),
labelled as UCI everywhere, never as a Shopify customer's numbers. Dates moved so the last sales day is yesterday.

## Try it

```sh
cd ~/TheTerminal_v2/backend_v2 && DEMO_DATA=uci sh scripts/dev_demo.sh   # loads the shop, about a minute
cd ~/TheTerminal_v2/frontend && npm run dev                               # then open http://localhost:3000
```

Pages: /command, /products (click "All products" on the right), any product, /customers.

## What changed in this milestone

| | Before (first run on real data) | Now |
|---|---|---|
| Shop size | 16 made-up products | 4,707 products, 5,852 customers, 39,516 orders, 1,014,945 order lines |
| Products 3D view | could not start (175 MB, 63 s) | the 150 best sellers, 94 KB, under 1 s, list matches the view |
| Store summary | slow while the 175 MB request ran | 0.5 s; the per-day chart reads only its 28 days (date index) |
| Source labels | "Shopify" on UCI data | "UCI" (a Shopify shop still says Shopify) |
| Stock | "0 in stock" (UCI has no stock data) | "no stock data"; no run-out risk without stock |
| Products header | text overlapped in a narrow window | wraps cleanly at 900 px |

## What a real shop will add that UCI cannot show

- Stock levels and run-out risk (UCI has none).
- Cities on the globe (UCI has only countries).
- Product types, so the 3D view gets colours (UCI has none: all grey).

## Checks

- 447 backend tests pass; every new test has a sabotage run that fails (no upsert, no node cap, full-history query,
  stock forced on, shop filter removed).
- Production build clean, 0 warnings. Code review by a separate reviewer: 1 critical + 5 should-fix, all fixed.
- Browser on UCI (1440 and 900 px): Command, Products, product page, Customers, 0 console errors.

## Real-data quirk

One UCI order of 80,995 units of a single product (a cancelled bulk order whose cancellation line was removed in
cleaning, see experiments/kumo_test/data/clean/DATA_CARD.md). Shown honestly as "too few sales to predict".
