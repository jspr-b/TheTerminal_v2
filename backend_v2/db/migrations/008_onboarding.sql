-- Onboarding (owner-approved, 2026-12-01): the shop owner's choice to send sales numbers to NVIDIA Kumo.
-- Off by default: nothing goes to Kumo until the owner says yes (CLAUDE.md privacy rule).
alter table merchants add column kumo_consent boolean not null default false;
alter table merchants add column kumo_consent_at timestamptz;
alter table merchants add column shop_domain text;
