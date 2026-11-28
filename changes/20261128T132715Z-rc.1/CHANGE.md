---
lab6_change:
  id: CHG-20261128T132715Z
  candidate: "itsmlab.local/lab6-candidate:3359110f8bb2"
  stable: "ghcr.io/swasik/svcdesk-v2-seeded:2.0.0"
  strategy: canary
  change_type: standard
  risk: low
  rollback_plan: "Restore stable/canary weights to 100/0 through Caddy; stable stays running throughout."
  started: 2026-11-28T13:27:15Z
  finished: 2026-11-28T13:27:47Z
  outcome: rolled-back
  reason: "canary completions stalled relative to stable traffic at weight 10"
  actions:
    - {at: 2026-11-28T13:27:15Z, action: "isolate candidate at weight zero", autonomy: closed-loop}
    - {at: 2026-11-28T13:27:16Z, action: "start candidate with unchanged service configuration", autonomy: closed-loop}
    - {at: 2026-11-28T13:27:22Z, action: "read step baseline counters at time 1795872441", autonomy: read-only}
    - {at: 2026-11-28T13:27:22Z, action: "set stable/canary weights 90/10", autonomy: closed-loop}
    - {at: 2026-11-28T13:27:27Z, action: "read canary counts: total=0 errors=0 slow=0 age=5s at=1795872446", autonomy: read-only}
    - {at: 2026-11-28T13:27:32Z, action: "read canary counts: total=14 errors=0 slow=0 age=10s at=1795872451", autonomy: read-only}
    - {at: 2026-11-28T13:27:37Z, action: "read canary counts: total=36 errors=0 slow=0 age=15s at=1795872456", autonomy: read-only}
    - {at: 2026-11-28T13:27:42Z, action: "read canary counts: total=40 errors=0 slow=0 age=20s at=1795872461", autonomy: read-only}
    - {at: 2026-11-28T13:27:42Z, action: "read recent completion rates canary=2.6 stable=35.9", autonomy: read-only}
    - {at: 2026-11-28T13:27:47Z, action: "read canary counts: total=40 errors=0 slow=0 age=25s at=1795872466", autonomy: read-only}
    - {at: 2026-11-28T13:27:47Z, action: "read recent completion rates canary=0.4 stable=36.00000000000001", autonomy: read-only}
    - {at: 2026-11-28T13:27:47Z, action: "restore stable/canary weights 100/0", autonomy: closed-loop}
---
# Change record

## Why this change type

This is a standard change within the pre-authorised laboratory procedure: identical service configuration, a retained stable instance, bounded traffic, recorded evidence and automatic rollback. A production rollout involving schema migrations or irreversible side effects would require a separately assessed normal change.

## Risk and what bounds it

Users can receive errors or timeouts before the next scrape and gate evaluation. At 40 requests/s and 10 percent exposure, a 15-second reaction costs about 60 requests for a complete hang. Low risk is conditional on this isolated, reversible procedure; the measured ceiling is 150, not a guarantee inferred from health checks. Reads are read-only; routing and automatic outcome decisions are closed-loop.
