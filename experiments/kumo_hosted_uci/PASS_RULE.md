# First hosted Kumo run on real shop data (PB0001 02/03)

Written BEFORE the run (2026-12-01). The result goes in RESULT.md; this file is not edited afterwards.

## What runs
- Data: the UCI demo shop (real UK online shop, CC BY 4.0). Only real fields leave the database: per product per day
  units, orders and revenue, plus product age and the product type. No customer, address, stock, warehouse or other
  simulated field (backend_v2/app/kumo.py `build_forecast_request`, `ontology.sales_history`).
- Model: NVIDIA Kumo Relational, hosted (build.nvidia.com free endpoint), the app's own request builder and client.
- Test as of 14 days ago: Kumo only sees sales before the cut-off day and predicts units sold in the 14 days after it.
  Those 14 days really happened, so each answer can be checked.
- Products: the app's own rule (3+ orders in the 56 days before the cut-off), best sellers first, at most
  2 calls (320 products) for this first run.

## Pass rule
1. Kumo answers for at least 95% of the products asked.
2. The real 14-day sales fall inside Kumo's low-high range (10th to 90th percentile) for 60% to 95% of products
   (a well-calibrated range holds for about 80%; much less means too narrow, much more means too wide to be useful).
3. Kumo's typical error (median absolute error, units) is no worse than 1.1x the simple guess "the next 14 days sell
   the same as the last 14".

All three pass: forecasts may be shown on the product page (marked as Kumo's range). Any fails: they are not shown
as trusted; the result is reported as is and the next step is decided with the owner. Sell-out risk stays hidden
either way until its own backtest (CLAUDE.md).
