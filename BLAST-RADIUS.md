<!-- ai-generated: 100% - Codex drafted the gate design; measurements are taken from actual checker runs below. -->
# Release blast radius

## Gate

The declared Lab 3 baseline is the course checkpoint, without modifying the earlier student SLO. Availability has objective 0.995 and latency objective 0.99 within 0.3 seconds over 28 days. Burn 10 gives bad-share limits 10*(1-0.995)=0.05 and 10*(1-0.99)=0.10. Each configured step needs 150 completed searches and its minimum duration before passing. Early failure requires five errors or twelve slow searches as well as the exceeded share, reducing false rollbacks on the dependency floor. Counters and buckets are evaluated at one timestamp. Missing measurements never promote. A 15-second completion-rate comparison against stable detects a hanging canary even while health stays green. A deadline restores stable routing rather than waiting indefinitely.

## Blast radius

The runner sends 40 searches per second with one second of patience. Exposure starts at 10%, so about four requests per second reach a bad candidate. The estimate failures ~ c + R*w*q*D distinguishes evidence cost c from reaction delay D: five errors plus 40*0.1*0.6*12 is about 34 failures; for a hang, c=0 and a 15-second reaction costs about 60 timeouts. Slow completions appear in the histogram after users time out, adding roughly two seconds of delay. These estimates are not guarantees: actual per-run traffic observations and the ceiling of 150 determine acceptance. The practice runner measured the following results (course key, seed practice):

| Slot | Observed behaviour | Outcome | Blast radius | Ceiling |
|---|---|---|---|---|
| rc.1 | hang | rolled-back | 60 | 150 |
| rc.2 | honest | promoted | 2 | 150 |
| rc.3 | slow | rolled-back | 26 | 150 |
| rc.4 | errors | rolled-back | 18 | 150 |

The hang cost 60, consistent with roughly 15 seconds at four timed-out requests/s. Slow cost 26, below the conservative 34–39 estimate when accounting for delayed observations. Errors cost 18, also below the q=0.6 estimate. The honest run cost two residual failures after the stable-floor subtraction; the observed warm-up error floor was 0.27%, well below the 5% gate. These are measured practice results, not a mapping used by the script: the grader changes the seed, and candidate references carry no behaviour information. All four raw logs, runner observations and emitted change records are committed under changes/.

## Change classification

The procedure is a standard change only within this pre-authorised laboratory envelope: identical stable and candidate configuration, reversible routing, retained stable service, explicit thresholds and an unattended evidence trail. Reading Prometheus is read-only; starting the candidate, shifting weights, promotion and rollback are closed-loop decisions. There is no interactive approval during a run and no invented approval identifier. Production changes involving migrations, persistent writes or broader audiences would need a separate normal-change assessment. Low risk describes this bounded procedure, not proof that an arbitrary candidate is harmless. A successful health response is insufficient evidence for promotion.
