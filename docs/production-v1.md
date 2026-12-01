# Production v1: end product first, then every step back to today

Owner answers 2026-11-27. Estimates are build days (one developer with an agent); waiting time is listed separately.
Items marked VERIFY are facts not confirmed yet; check them before building on them.

## 1. The end product (v1)

| Decision | v1 |
|---|---|
| User | Shopify store owner, small to medium shop (up to ~500 products) |
| Way in | Own website, "Sign in with Shopify" (no App Store listing) |
| Logins | One login per shop (the owner) |
| Payment | Stripe subscription on our website |
| Pages | Command, Products list, product page (assumed list + page; owner skipped the question) |
| Predictions | Every Kumo endpoint on Command and the product pages, each shown only after its backtest passes |
| Customers | Exact shipping addresses on Command, as now (Shopify protected customer data, level 2) |
| Freshness | Shopify data live (webhooks); Kumo as often as the measured cost allows |
| History | Everything the shop has, stored in our database |
| Notifications | None (in the app only) |
| Devices | Desktop only |
| Not in v1 | Ads/Money/Support pages, Customers page, team members, mobile, emails, Kumo Forecast/Anomaly |

In one sentence: **a shop owner signs in with Shopify on our site, pays with Stripe, and from then on sees their whole store live on Command and the product pages, with Kumo's tested 14-day predictions.**

## 2. The app skeleton: every part, today, and what it needs

### 2.1 Website and account
| Part | Today | Needs |
|---|---|---|
| Landing + pricing page | missing | one page, plan and price |
| Sign in with Shopify (OAuth) | missing (dev token) | Shopify app in the Partner dashboard, OAuth install, session, merchant row created |
| Stripe subscription | missing | Stripe Checkout, webhook for paid/cancelled, app locked when not paid |
| Account page | missing | plan, billing portal link, disconnect and delete my data |
| Legal pages | missing | privacy policy, terms, data processing (EU/GDPR), sub-processors (NVIDIA, Nango, Supabase, Stripe) |

CHECKED 2026-11-27: Shopify's App Store requirement 1.2 says apps charge through Shopify Billing or App Pricing. On the Shopify developer forum (Shopify staff, 2026) unlisted public apps are held to the same rule for merchants acquired through Shopify; no exemptions for owning your own billing. Custom-distribution apps install on one store (or one Plus organisation) only. So Stripe for every shop is very likely not allowed. **Owner decision needed:** Shopify Billing (Shopify takes a revenue share) or ask Shopify for an exemption.

### 2.2 Data in
| Part | Today | Needs |
|---|---|---|
| Connect store via Nango | built (dev store, by hand) | connect started right after sign-in |
| Full history import | importer for 5 models | all history. CHECKED: `read_orders` gives 60 days; add `read_all_orders` next to it. For a Partner-organisation app: Dev Dashboard → Apps → our app → Settings → Access requests → Read all orders → Request access, explain why (14-day demand forecasts need last year's season). After approval, declare the scope and deploy. Our own dev store needs no approval if the app is made under the merchant organisation. |
| Refunds, fulfillments | tables only | Nango syncs + importer |
| Live updates | missing | Shopify webhooks (orders, inventory, products, refunds, fulfillments, customers) → small upserts; nightly full sync as a safety net |
| Database | 6 migrations, isolation tested | production Postgres (EU), backups, indexes for 50k+ orders |

### 2.3 Kumo engine
| Part | Today | Needs |
|---|---|---|
| Request builder (no personal data) | built, tested | unchanged |
| Hosted client | built; retries done | key; batching 160 items per call; call budget |
| Cost and speed per shop | unknown | measure on demo and dev store |
| Schedule | missing | frequency set from the measured cost; also after big data changes |
| Stale handling | built | stale after a set age |
| Terms | missing | NVIDIA written terms for commercial use at that frequency |

### 2.4 Proof (only tested predictions show)
| Part | Today | Needs |
|---|---|---|
| Backtest tool | scripts only | one tool, pass rule written first |
| Claims register | missing | docs/claims.md; the catalog blocks anything without a pass |
| Backtests | #1 narrow pass (old data); sell-out untested | #1 on public data, then #1 and sell-out (#3) on the pilot store, plus every other Kumo endpoint on Command and the product pages |

### 2.5 Pages
| Page | Built | Needs for real data |
|---|---|---|
| Command | globe, stock per location, location card, customer dots + card (exact address), store panel, needs attention, sell-out (held back) | live updates, empty/error/stale states, speed with 500 products / 50k orders |
| Products list | products world, galaxy, bought together, track record | track record from real runs |
| Product page | stock, sales, range, variants, bought together, sell-out (held back) | same |
| Login | dev token | session from Sign in with Shopify |

### 2.6 Running it
| Part | Today | Needs |
|---|---|---|
| Hosting | none | API container, web app, Postgres (EU) |
| CI | none | tests, typecheck, production build, bundle audit on every push |
| Monitoring | logs only | error tracking, uptime, alert when Kumo runs or webhooks stop |
| Secrets | local .env | host secret store |

### 2.7 Rules
| Rule | Needs |
|---|---|
| Shopify mandatory privacy webhooks | customers/data_request, customers/redact, shop/redact |
| Shopify protected customer data level 2 (addresses) | request and approval |
| GDPR (EU) | privacy policy, data processing agreement, delete-my-data works |
| NVIDIA | terms in writing |
| Stripe | account, tax settings |

## 3. Reverse path: from the end product back to today

Each line needs the line below it.

| # | To have... | ...first need | Build days | Waiting |
|---|---|---|---|---|
| 12 | Paying shops use it | Stripe subscription, account and legal pages | 4 | Stripe account |
| 11 | Shops sign in themselves | OAuth install, Nango connect after sign-in, real session | 4 | Shopify app setup |
| 10 | Worth opening to shops | Pilot shop proven for 14 days | 2 (fixes) | 14 days |
| 9 | Pilot can start | Online: hosting, CI, monitoring, privacy webhooks | 4 | hosting choice |
| 8 | Shopify allows our data use | Level 2 data + read_all_orders approved | 0.5 (request) | Shopify review (VERIFY time) |
| 7 | Pages honest | Every shown prediction passed (claims register) | 2 | pilot data |
| 6 | Pages live | Webhooks → database → screen | 3 | |
| 5 | Backtests meaningful | Full history, refunds, fulfillments | 3 | |
| 4 | Kumo current | Schedule from measured cost, stale age | 1.5 | |
| 3 | Schedule possible | Cost and speed per shop measured, batching, budget | 1.5 | |
| 2 | Kumo trustworthy | First hosted runs end to end; #1 backtest on public data; #7 retest | 3 | |
| 1 | Kumo runs | NVIDIA key in backend_v2/.env | 0 | owner, minutes |
| | **Total** | | **~29 build days** | |

## 4. Order and timeline (Kumo first, sign-in and payment last)

| Week | Build | Owner / waiting |
|---|---|---|
| 1 | Steps 1-3: Kumo for real, cost measured, backtest tool | key; ask NVIDIA for terms; look for a pilot shop |
| 2 | Steps 4-5: Kumo schedule; full history, refunds, fulfillments | request Shopify level 2 + read_all_orders early (review takes time) |
| 3 | Step 6 live webhooks; step 9 hosting, CI, monitoring, privacy webhooks | choose hosting; Stripe account |
| 4 | Pilot connected by hand; step 7 backtests | pilot day 1 |
| 5-6 | Steps 11-12: Sign in with Shopify, Stripe, account and legal pages (built during the pilot) | pilot runs 14 days |
| 7 | Step 10: pilot fixes, final click-through | pilot results |

About **7 weeks** if the key comes this week, Shopify approves the data scopes in time and a pilot shop starts by week 4.
Biggest risks: the pilot shop, Shopify's review time, and billing (Stripe is very likely not allowed; decide before step 12).
