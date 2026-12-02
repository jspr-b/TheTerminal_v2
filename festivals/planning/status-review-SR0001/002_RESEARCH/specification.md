---
id: research-specification
aliases:
  - specification
  - spec
  - requirements
  - design
description: Template for requirements and design specification documents
research_type: specification
---

# Target: production v1 (from CLAUDE.md, owner 2026-11-27)

| Part | End state | Today |
|---|---|---|
| Way in | Our website, Connect Shopify, 2 clicks to the first forecast | Built locally; Allow step untested |
| Data | Every order ever, stock, deliveries, refunds; updates live | Last 60 days of orders, stock, products, customers; hourly |
| Predictions | Kumo 14-day ranges (median + 10-90) per product, only where the backtest passes | Kumo ranges shown; no automatic backtest gate |
| Refresh | Nightly Kumo, stale label when old | Stale label only |
| Online | Real address, monitored | Mac only |
| Account | Sign in with Shopify, subscription, delete my data | Dev token |
