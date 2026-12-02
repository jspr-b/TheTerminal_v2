---
fest_type: task
fest_id: 01_connect_shopify.md
fest_name: connect_shopify
fest_parent: 03_onboarding
fest_order: 1
fest_status: pending
fest_autonomy: medium
fest_created: 2026-12-02T16:16:29.54128+01:00
fest_tracking: true
---

# Task: Connect Shopify in 2 clicks (external site)

## Objective

Owner-approved onboarding (docs/mockups/onboarding.html): store name + Connect Shopify on our own site, Shopify's Allow in a pop-up through Nango, back on our site.

## Requirements

- [x] /start page: store name, Connect Shopify, Kumo box (ticked), plain errors, Cancel while Shopify is open
- [x] Backend: /onboarding/session (Nango connect session, store name cleaned), /onboarding/complete (checks with Nango the connection is this user's Shopify store)
- [x] Nango "shopify" integration asks read-only scopes: read_products, read_inventory, read_locations, read_orders, read_customers, read_fulfillments
- [ ] Owner clicks it through on his test store (real Shopify login + Allow)

## Findings

- Backend work (onboarding.py, 008_onboarding.sql, test_onboarding.py, nango-integrations/shopify) was found unsaved on 2026-12-02 from an earlier session; reviewed and kept.
- Browser: Connect opened Shopify's real login (accounts.shopify.com). Nango's closed-window check fired while Shopify was still open: removed, Cancel link instead.
- Local only: Nango tells the backend through the browser (complete call), checked server-side; the auth webhook comes with hosting.

### Owner click-through 2026-12-02 (first try)
- Our side worked: POST /onboarding/session -> Nango connect session 201; Shopify's pop-up opened.
- Shopify refused: "Oauth error invalid_request: The redirect_uri and application url must have matching hosts".
  Cause: the Shopify app (client id ending cdbb, Nango integration "shopify") has an App URL on another host than
  Nango's callback (https://api.nango.dev/oauth/callback). Fix is in the owner's Shopify Dev Dashboard: App URL
  https://api.nango.dev, redirect URL https://api.nango.dev/oauth/callback, not embedded; release a new version.

## Done When

- [ ] Owner connects test-z23ov9ar through /start and lands on Command with his store
