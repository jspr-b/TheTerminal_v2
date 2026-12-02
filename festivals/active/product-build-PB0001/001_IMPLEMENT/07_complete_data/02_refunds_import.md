---
fest_type: task
fest_id: 02_refunds_import.md
fest_name: refunds_import
fest_parent: 07_complete_data
fest_order: 2
fest_status: pending
fest_autonomy: medium
fest_created: 2026-12-01T14:48:56.373933+01:00
fest_tracking: true
---

# Task: refunds import

## Objective

Nango sync and importer for refunds and refund lines into the existing tables.

## Requirements

- [ ] Upsert on (merchant_id, source, external_id); second import adds no duplicates
- [ ] Isolation test
- [ ] No names, emails or addresses stored

## Done When

- [ ] All requirements met
