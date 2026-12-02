# Findings

| ID | Finding | Confidence |
|---|---|---|
| F1 | Milestone 1 (real data) is done; milestone 2 (real Kumo in the app) works but its quality gates are not run | high (code + DB) |
| F2 | Nothing runs by itself yet: no scheduler, no webhooks. Forecasts only appear when started | high (no scheduler code) |
| F3 | Nothing is online: no container, no CI, no hosting | high |
| F4 | Onboarding already does most of sequence 11 task 02 (connect + import start by themselves) | high (b78aa1a) |
| F5 | The test store cannot show forecasts until it has orders | high (0 orders) |
| F6 | The proof sequence has no backtest tool or claims file yet; one hand-made backtest exists | high |
| F7 | Three older festivals (KF0001 6%, SM0001 0%, PP0001 0%) overlap PB0001 and are not being followed | medium |
| F8 | Owner-only items (pilot store, terms, billing, approvals) block milestones 4-6, not the building | high |
