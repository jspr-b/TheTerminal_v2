---
fest_type: task
fest_id: 01_shopify_webhooks.md
fest_name: shopify_webhooks
fest_parent: 05_live_updates
fest_order: 1
fest_status: pending
fest_autonomy: medium
fest_created: 2026-12-01T15:11:47.45097+01:00
fest_tracking: true
---

# Task: shopify webhooks

## Objective

Receive Shopify webhooks (orders, inventory levels, products, refunds, fulfillments, customers) via Nango and upsert only what changed.

## Requirements

- [ ] HMAC/signature check with a bad-signature test
- [ ] Same upsert as the import, no duplicates
- [ ] Isolation test

## Done When

- [ ] All requirements met
