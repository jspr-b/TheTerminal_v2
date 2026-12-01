# First hosted Kumo run on the UCI shop: PASSED (2026-12-01)

Rule: PASS_RULE.md (written before the run). Data: results.json. Visual: docs/demos/m2-kumo-progress.html.

- Cut-off 2026-11-17 (shifted UCI dates), predicted 17-30 Nov, 320 best sellers, 2 calls of 1.7 s, 11.9 MB sent.
- Answered 320/320 (rule: 95%+). PASS
- Real sales inside Kumo's 10-90 range: 85% (rule: 60-95%). 21 below, 27 above. PASS
- Median miss: Kumo 90 units, simple guess (last 14 days) 154 units, 41% lower (rule: no worse than 1.1x). PASS
- Kumo closer than the simple guess on 224 of 320 products. Median bias +3%.
- Misses are sudden spikes (Rabbit Night Light 7,982 vs high 6,717; Small Popcorn Holder 7,778 vs 4,868).
- NVIDIA's API changed since 2026-11-08: (1) only one link out of the instance table (sales_daily now links to
  products), (2) no date inside a related table's key (sales_daily gets sale_id). Both covered by tests in
  test_kumo.py, sabotage-checked. Leak test now finds the date column by name.
- Limits: one shop, one window (the Christmas run-up), best sellers only. Sell-out risk still needs its own backtest.
