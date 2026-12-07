# Plan: first real test

## Level A: silent pilot (about 3-4 build days + owner tasks)
| Step | What | Who | Days | PB0001 place |
|---|---|---|---|---|
| 1 | Allow click-through on our test store | owner | 5 min | 03/01 |
| 2 | Database that survives restarts (pilot mode) | me | 1 | new task in 06 complete_data |
| 3 | Request read_all_orders in the Shopify dashboard | owner | wait | 06/01 |
| 4 | Find a pilot merchant, written OK (data use, NVIDIA as processor, deletion) | owner | wait | new owner task in 05 compliance |
| 5 | Install on the pilot store (custom distribution link; fallback F5) | owner + me | 1 h | 03/01 |
| 6 | Backtest on the pilot's past windows, through the app's data | me | 1 | 10/01 backtest_tool |
| 7 | Delete-my-data script | me | 0.5 | 05/01 |
| 8 | Demo for the pilot: his globe, forecasts, backtest result | me | 0.5 | |

## Level B: merchant uses it (about 8-12 more build days)
Online (13 operations), real login (04 sign_in), Nango webhook (03/05), privacy webhooks (05/01), nightly Kumo (11/01), alerts (13/03).

Biggest risk to the date: finding a pilot merchant and Shopify's read_all_orders approval. Start both now.
