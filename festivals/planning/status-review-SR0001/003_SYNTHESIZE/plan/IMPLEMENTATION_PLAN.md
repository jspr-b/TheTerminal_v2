# Plan (continues in PB0001; number = build order)

| Step | What | Festival place | Visible result | Waits on owner? |
|---|---|---|---|---|
| 1 | Close Kumo gates + onboarding check | 02/04-07, 04/01 | Onboarding works on your store | D1: click Allow |
| 2 | Product colours from names | 03/06 | Galaxy in colours | no |
| 3 | Backtest tool + claims list | 05/01-02 | Only tested predictions show | no |
| 4 | Runs by itself: hourly import, nightly Kumo | 06/01, 06/03 | Fresh forecasts every morning | no |
| 5 | Full history, refunds, deliveries | 07 | Deliveries on the globe | read_all_orders request |
| 6 | Live updates (webhooks) | 08 | Changes within minutes | no |
| 7 | Online: CI, container, monitoring | 09 | A real web address | D6 hosting |
| 8 | Privacy webhooks + terms | 10 | Allowed to take real shops | NVIDIA/Shopify terms |
| 9 | Real sign-in | 11/03 (01-02 largely done by onboarding) | Your own login | no |
| 10 | Subscription + account | 12 | Paying customers | D5 billing |
| side | Pilot store backtests | 05/03 | Proof on real merchant data | pilot store |

Risks: Shopify and NVIDIA approvals can take weeks, so start them now; the test store's empty sales hide bugs that only real orders show.
