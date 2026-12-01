# Demo notes: the app on the UCI shop (2026-11-27)

Loaded: 4,707 products, 5,852 customers, 39,516 orders, 1,014,945 lines (under a minute).
Festival: PB0001 01_real_data_demo. Screens: ~/.hermes/cache/scratch/uci-{command,product,products}.png

| Page / endpoint | Result on real data |
|---|---|
| GET /command | 0.05 s, OK |
| GET /command/summary | no answer within 120 s in curl; the page did show it later. Too slow |
| GET /products/overview | 0.7 s, OK |
| GET /products/pairs | 27.6 s and 175 MB: the 3D Products view cannot start (663 MB in the browser) |
| Product page | works; honest "too few sales" and "0 in stock" |
| Command | numbers shown, globe empty (UCI has no cities); chips say SHOPIFY for UCI data |

Real-data quirk: one UCI order of 80,995 units of one product (a cancelled bulk order whose cancellation
line was removed in cleaning, see DATA_CARD.md). Shown honestly as too few sales to predict.
