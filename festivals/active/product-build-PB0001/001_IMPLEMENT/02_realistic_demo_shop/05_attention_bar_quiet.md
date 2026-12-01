---
fest_type: task
fest_id: 05_attention_bar_quiet.md
fest_name: attention_bar_quiet
fest_parent: 02_realistic_demo_shop
fest_order: 5
fest_status: completed
fest_autonomy: medium
fest_created: 2026-12-01T20:55:14.889049+01:00
fest_updated: 2026-12-01T21:03:58.942045+01:00
fest_tracking: true
---


# Task: attention bar quiet

## Objective

Command: the 'Needs attention' bar takes no space while it has nothing to show (before Kumo's first run); it fills by itself afterwards.

## Requirements

- [x] Empty: one quiet line instead of a big empty bar
- [x] With items: as before
- [x] Checked in the browser

## Findings

- Command.tsx: when Needs attention has nothing (before Kumo's first run: "fills in once Kumo has made predictions";
  later "nothing stands out right now") the big bar is not drawn and the globe gets the room; a quiet line sits at the
  bottom. With items it is the old bar. Browser on UCI: no big bar, line shown, 0 errors.

## Done When

- [x] All requirements met