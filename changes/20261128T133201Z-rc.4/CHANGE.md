---
lab6_change:
  id: CHG-20261128T133201Z
  candidate: "itsmlab.local/lab6-candidate:54945f0a093d"
  stable: "ghcr.io/swasik/svcdesk-v2-seeded:2.0.0"
  strategy: canary
  change_type: standard
  risk: low
  rollback_plan: "Restore stable/canary weights to 100/0 through Caddy; stable stays running throughout."
  started: 2026-11-28T13:32:01Z
  finished: 2026-11-28T13:32:18Z
  outcome: rolled-back
  reason: "availability: 10 errors in 20 canary searches exceeds bad-share threshold 0.05"
  actions:
    - {at: 2026-11-28T13:32:01Z, action: "isolate candidate at weight zero", autonomy: closed-loop}
    - {at: 2026-11-28T13:32:02Z, action: "start candidate with unchanged service configuration", autonomy: closed-loop}
    - {at: 2026-11-28T13:32:08Z, action: "read step baseline counters at time 1795872727", autonomy: read-only}
    - {at: 2026-11-28T13:32:08Z, action: "set stable/canary weights 90/10", autonomy: closed-loop}
    - {at: 2026-11-28T13:32:13Z, action: "read canary counts: total=0 errors=0 slow=0 age=5s at=1795872732", autonomy: read-only}
    - {at: 2026-11-28T13:32:18Z, action: "read canary counts: total=20 errors=10 slow=0 age=10s at=1795872737", autonomy: read-only}
    - {at: 2026-11-28T13:32:18Z, action: "restore stable/canary weights 100/0", autonomy: closed-loop}
---
# Change record

## Why this change type

This is a standard change within the pre-authorised laboratory procedure: identical service configuration, a retained stable instance, bounded traffic, recorded evidence and automatic rollback. A production rollout involving schema migrations or irreversible side effects would require a separately assessed normal change.

## Risk and what bounds it

Users can receive errors or timeouts before the next scrape and gate evaluation. At 40 requests/s and 10 percent exposure, a 15-second reaction costs about 60 requests for a complete hang. Low risk is conditional on this isolated, reversible procedure; the measured ceiling is 150, not a guarantee inferred from health checks. Reads are read-only; routing and automatic outcome decisions are closed-loop.
