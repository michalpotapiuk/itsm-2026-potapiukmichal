---
lab6_change:
  id: CHG-20261128T132840Z
  candidate: "itsmlab.local/lab6-candidate:8f0b56d9208d"
  stable: "ghcr.io/swasik/svcdesk-v2-seeded:2.0.0"
  strategy: canary
  change_type: standard
  risk: low
  rollback_plan: "Restore stable/canary weights to 100/0 through Caddy; stable stays running throughout."
  started: 2026-11-28T13:28:40Z
  finished: 2026-11-28T13:29:53Z
  outcome: promoted
  reason: "all configured steps met duration, sample count, burn thresholds and throughput checks"
  actions:
    - {at: 2026-11-28T13:28:40Z, action: "isolate candidate at weight zero", autonomy: closed-loop}
    - {at: 2026-11-28T13:28:41Z, action: "start candidate with unchanged service configuration", autonomy: closed-loop}
    - {at: 2026-11-28T13:28:47Z, action: "read step baseline counters at time 1795872526", autonomy: read-only}
    - {at: 2026-11-28T13:28:47Z, action: "set stable/canary weights 90/10", autonomy: closed-loop}
    - {at: 2026-11-28T13:28:52Z, action: "read canary counts: total=0 errors=0 slow=0 age=5s at=1795872531", autonomy: read-only}
    - {at: 2026-11-28T13:28:57Z, action: "read canary counts: total=20 errors=0 slow=0 age=10s at=1795872536", autonomy: read-only}
    - {at: 2026-11-28T13:29:02Z, action: "read canary counts: total=40 errors=0 slow=0 age=15s at=1795872541", autonomy: read-only}
    - {at: 2026-11-28T13:29:07Z, action: "read canary counts: total=60 errors=0 slow=0 age=20s at=1795872546", autonomy: read-only}
    - {at: 2026-11-28T13:29:08Z, action: "read recent completion rates canary=4 stable=36.1", autonomy: read-only}
    - {at: 2026-11-28T13:29:13Z, action: "read canary counts: total=80 errors=0 slow=0 age=26s at=1795872552", autonomy: read-only}
    - {at: 2026-11-28T13:29:13Z, action: "read recent completion rates canary=4 stable=36", autonomy: read-only}
    - {at: 2026-11-28T13:29:18Z, action: "read canary counts: total=100 errors=0 slow=0 age=31s at=1795872557", autonomy: read-only}
    - {at: 2026-11-28T13:29:18Z, action: "read recent completion rates canary=4 stable=36", autonomy: read-only}
    - {at: 2026-11-28T13:29:23Z, action: "read canary counts: total=120 errors=0 slow=0 age=36s at=1795872562", autonomy: read-only}
    - {at: 2026-11-28T13:29:23Z, action: "read recent completion rates canary=4 stable=36", autonomy: read-only}
    - {at: 2026-11-28T13:29:28Z, action: "read canary counts: total=140 errors=0 slow=0 age=41s at=1795872567", autonomy: read-only}
    - {at: 2026-11-28T13:29:28Z, action: "read recent completion rates canary=3.99800099950025 stable=36", autonomy: read-only}
    - {at: 2026-11-28T13:29:33Z, action: "read canary counts: total=160 errors=0 slow=0 age=46s at=1795872572", autonomy: read-only}
    - {at: 2026-11-28T13:29:33Z, action: "read recent completion rates canary=4 stable=35.98920323902829", autonomy: read-only}
    - {at: 2026-11-28T13:29:33Z, action: "read step baseline counters at time 1795872572", autonomy: read-only}
    - {at: 2026-11-28T13:29:33Z, action: "set stable/canary weights 50/50", autonomy: closed-loop}
    - {at: 2026-11-28T13:29:38Z, action: "read canary counts: total=20 errors=0 slow=0 age=5s at=1795872577", autonomy: read-only}
    - {at: 2026-11-28T13:29:43Z, action: "read canary counts: total=120 errors=1 slow=0 age=10s at=1795872582", autonomy: read-only}
    - {at: 2026-11-28T13:29:48Z, action: "read canary counts: total=220 errors=2 slow=0 age=15s at=1795872587", autonomy: read-only}
    - {at: 2026-11-28T13:29:53Z, action: "read canary counts: total=320 errors=3 slow=0 age=20s at=1795872592", autonomy: read-only}
    - {at: 2026-11-28T13:29:53Z, action: "read recent completion rates canary=20 stable=20.1", autonomy: read-only}
    - {at: 2026-11-28T13:29:53Z, action: "promote candidate with weights 0/100 after every measured step passed", autonomy: closed-loop}
---
# Change record

## Why this change type

This is a standard change within the pre-authorised laboratory procedure: identical service configuration, a retained stable instance, bounded traffic, recorded evidence and automatic rollback. A production rollout involving schema migrations or irreversible side effects would require a separately assessed normal change.

## Risk and what bounds it

Users can receive errors or timeouts before the next scrape and gate evaluation. At 40 requests/s and 10 percent exposure, a 15-second reaction costs about 60 requests for a complete hang. Low risk is conditional on this isolated, reversible procedure; the measured ceiling is 150, not a guarantee inferred from health checks. Reads are read-only; routing and automatic outcome decisions are closed-loop.
