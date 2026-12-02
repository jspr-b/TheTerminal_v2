---
fest_type: task
fest_id: 05_nango_auth_webhook.md
fest_name: nango_auth_webhook
fest_parent: 03_onboarding
fest_order: 5
fest_status: pending
fest_autonomy: medium
fest_created: 2026-12-02T21:14:02.295651+01:00
fest_tracking: true
---

# Task: nango auth webhook

## Objective

Nango tells our server itself when a client connects (or disconnects) an app, signed, instead of only trusting the browser's
"complete" call. Needed before going online (integration flow board, security row "Nango message to our server").

## Requirements

- [ ] POST /webhooks/nango: checks Nango's signature, refuses unsigned or wrong ones (401)
- [ ] auth/creation for a connection we know: marks the integration connected; unknown connection: ignored
- [ ] connection deleted (client revoked access): integration marked revoked, no more imports
- [ ] Tests with a fake signature, each sabotage-checked (signature check off must fail a test)
- [ ] Webhook URL set in Nango once we have a public address (14 operations); until then the browser path stays

## Done When

- [ ] All requirements met
