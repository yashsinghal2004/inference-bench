# Audit of 2026-12-25

- `protected_hashes.sha256`: hashes of plans, workloads, configs and results committed at
  `999da10`, taken before any change. Check with `sha256sum -c` from the project root.
- `schedule_audit_historical.json`: arrival offsets actually used by the old runs; six
  duplicated pairs between runs that were presented as independent.
- `schedule_audit_planned_v3.json`: the corrected suites' planned schedules; no collisions.
- `measurement_audit.{json,md}`: saved cells recomputed from raw records by separate code.

Runs without a `seed_scheme` in their manifest are **legacy**: valid records of what ran, not
independent of each other.
