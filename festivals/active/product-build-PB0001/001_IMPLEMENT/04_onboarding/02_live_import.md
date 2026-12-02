---
fest_type: task
fest_id: 02_live_import.md
fest_name: live_import
fest_parent: 04_onboarding
fest_order: 2
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-02T16:16:29.541637+01:00
fest_updated: 2026-12-02T16:32:22.62912+01:00
fest_tracking: true
---


# Task: Store builds itself after Allow

## Objective

Command?welcome=1 shows the store coming in (status line, counts) and reloads once when the import finishes so the globe fills.

## Requirements

- [x] WelcomePanel polls /merchants/{id}/onboarding-status
- [x] Shop chosen in onboarding is used on every page (browser keeps it)
- [x] Demo shops without a Shopify connection count as already in

## Findings

- Browser: test store (3 locations, 17 products, 0 orders) and UCI shop (2 warehouses, 4,707 products) both shown; panel stops above Needs attention.

## Done When

- [x] Both shops verified in the browser, 0 console errors