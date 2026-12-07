# Requirements (P0 must, P1 should, P2 nice) and research questions

| ID | Requirement | Priority | Source |
|---|---|---|---|
| R1 | A store outside our Shopify organisation can connect through our external site (not the App Store) | P0 | owner 2026-12-02 "external, not in the marketplace" |
| R2 | We are allowed to read the data we need: products, stock, locations, orders incl. history, customers, deliveries | P0 | owner "not sure if we are allowed to have all the data" |
| R3 | His data is kept between restarts | P0 | finding: demo database resets |
| R4 | Kumo runs on his data; only sales numbers go to NVIDIA; only with his OK | P0 | CLAUDE.md privacy rule |
| R5 | Backtest on his own data with a pass rule written first | P0 | CLAUDE.md, How we build |
| R6 | Delete his data on request | P0 | Shopify terms, GDPR |
| R7 | Billing through Stripe, not Shopify | P1 | owner 2026-12-02 |
| R8 | He can log in and use it himself on a real address (Vercel) | P1 | owner "Vercel server" |
| R9 | Estimate: how many build days and owner waiting time | P0 | owner request |

## Research questions (answered in 002_RESEARCH)
- RQ1 Can a custom-distribution app install on a store we do not own, through Nango's OAuth? If not, what is the route?
- RQ2 What do read_all_orders and protected customer data need, for custom vs public-unlisted apps; how long?
- RQ3 Is Stripe allowed for each distribution type?
- RQ4 Which Shopify compliance webhooks are mandatory for which distribution type?
- RQ5 What do NVIDIA's terms allow for hosted Kumo with a customer's data (commercial use, data retention)?
- RQ6 Nango: plan limits for connections, syncs and environments; does dev environment suffice for a pilot?
- RQ7 Hosting for level B: Vercel frontend + where the Python backend and Postgres run; cost
- RQ8 Our code: exactly which parts are missing or break on a real store (database, import size, history, Kumo time)
- RQ9 GDPR: what a pilot agreement must contain (data processing agreement, sub-processors)
