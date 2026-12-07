# Decisions for the owner

| # | Question | Proposal |
|---|---|---|
| D1 | Level A (silent pilot) first, or straight to B? | A first: about a week, proves Kumo on real data before paying for hosting |
| D2 | Distribution for the pilot | Custom distribution (no review, Stripe fine); fallback F5 if it will not install |
| D3 | Billing | Stripe for clients from our website; a Shopify pricing path only when going public unlisted |
| D4 | Which pilot merchant | 6+ months of orders, 50+ orders a month, paid Shopify plan |
| D5 | Where the pilot database lives | Local Postgres that does not reset (A); managed Postgres (B) |
