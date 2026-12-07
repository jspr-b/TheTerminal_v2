# Input

Owner, 2026-12-02: "research with a festival on how much needs to be doen for first real test".
Context the same day: The Terminal is an external site (Vercel), not in the Shopify marketplace; owner unsure whether
we may have all the Shopify data; Stripe preferred for billing.

## Sources
- backend_v2/scripts/dev_demo.sh (demo database), app/onboarding.py, app/forecast.py, experiments/kumo_hosted_uci/
- Nango API: integration "shopify" now client id ending 2828, read-only scopes; "shopify-cc" holds the test store
- Shopify App Store requirements 1.2; community.shopify.dev staff answers (July 2026) on unlisted apps and billing;
  Fivetran, Adapt, Yasan, Codat setup guides on custom distribution, read_all_orders, protected customer data
