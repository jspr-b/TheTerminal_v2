---
id: research-analysis
aliases:
  - analysis
  - deep-dive
  - technical-analysis
description: Template for deep-dive analysis documents on specific topics
research_type: analysis
---

# Analysis

## Already works (no work needed)
| Part | Evidence |
|---|---|
| Connect page, Shopify pop-up through Nango, ownership check, import, Kumo after import | PB0001 03; b78aa1a; 494 tests |
| Kumo reliable, call limit, cost log, consent | PB0001 02 closed (d9ac2d0) |
| Only sales numbers go to NVIDIA | test_kumo_payload_has_no_personal_data_or_titles |
| Backtest method | experiments/kumo_hosted_uci/backtest.py: 85% inside the range on UCI |
| Nango syncs hourly and keeps the data on its side | test store, all runs SUCCESS |

## Missing for level A (silent pilot)
| # | What | Why it matters | Size |
|---|---|---|---|
| A1 | **A database that survives a restart** | dev_demo.sh builds a fresh database in /tmp on every start and deletes it on stop: a pilot's data and forecasts would vanish | 1 day |
| A2 | Allow click-through proven | the client path has never completed with a real login | owner, 5 min |
| A3 | Install path for a store outside our organisation | custom distribution gives one install link per store; guides disagree whether it works for a store we do not own (VERIFY on the pilot) | owner + 1 h |
| A4 | Full order history | read_orders = last 60 days; Kumo uses last year's season; needs read_all_orders (request in the dashboard; guides say custom apps get it quickly; reinstall after) | owner request, days |
| A5 | Backtest on the pilot's own history | with full history we can test past 14-day windows on day 1, no waiting | 1 day |
| A6 | Delete a pilot's data on request | promise in the pilot agreement; a script now, Shopify's webhooks in level B | 0.5 day |
| A7 | Agreement + privacy | CLAUDE.md: real merchant data needs the owner's confirmation; the merchant agrees in writing; NVIDIA named as processor; NVIDIA terms for commercial use (blocked) | owner |

## Extra for level B (merchant uses it)
| # | What | Size |
|---|---|---|
| B1 | Online: frontend on Vercel, backend host, managed Postgres, secrets in the host | 3-4 days |
| B2 | Real login (merchant sees only his shop) | 2-3 days |
| B3 | Nango signed webhook (connect, disconnect) | 1 day |
| B4 | Shopify privacy webhooks (data request, delete customer, delete shop) | 1 day |
| B5 | Nightly Kumo | 1-2 days |
| B6 | Error alerts and uptime check | 1 day |
