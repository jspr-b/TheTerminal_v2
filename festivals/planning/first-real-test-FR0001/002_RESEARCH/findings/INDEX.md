# Findings

| ID | Finding | Confidence |
|---|---|---|
| F1 | Every Shopify integration is technically a Shopify app; off-marketplace means custom distribution (1 store, no review) or public unlisted (review) | high (Shopify docs, staff) |
| F2 | Stripe is allowed for merchants found outside Shopify; a public app still needs a Shopify pricing path to pass review; custom distribution needs no review | high (staff answers July 2026) |
| F3 | Custom distribution grants protected customer data automatically; customer details need the store on a paid Shopify plan | medium (Adapt guide) |
| F4 | Whether custom distribution installs on a store outside our organisation: guides disagree | low, VERIFY with the pilot |
| F5 | Fallback if F4 fails: the merchant creates the app in his own account and shares its keys through Nango; "shopify-cc" already works this way (our test store) | high |
| F6 | The demo database is thrown away on every restart: not usable for a pilot | high (dev_demo.sh) |
| F7 | A backtest can run on day 1 using past windows, if full history (read_all_orders) is granted | high |
| F8 | Level A needs no hosting, login or webhooks: about 3-4 build days plus owner tasks | medium (estimate) |
