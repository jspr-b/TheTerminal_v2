-- Cost per Kumo run (PB0001 01/02): how many calls and request bytes each run used.
alter table kumo_runs add column calls integer not null default 0;
alter table kumo_runs add column payload_bytes bigint not null default 0;
