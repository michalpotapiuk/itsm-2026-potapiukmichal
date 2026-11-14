---
lab5_triage:
  image: ghcr.io/michalpotapiuk/itsm-2026-potapiukmichal@sha256:f5d52563f7832cba8b6b3e015af1e22b161838e7f68182d276590b609b558991
  sarif_receipt: 409
---
<!-- ai-generated: 100% - Codex drafted this analysis from the actual Trivy reports, receipted SARIF, code inspection and measured bake-off. -->
# Triage

The runtime image uses `python:3.13-slim` pinned by digest, upgrades Debian packages during the build,
and uninstalls pip after installing application dependencies. Pip is not needed to run svcdesk, so its
vendored dependencies need not remain in the runtime. The initial image scan reported the three
Starlette vulnerabilities below. After the dependency update, Trivy found no fixable HIGH/CRITICAL
vulnerabilities and all ten API integration checks passed. Neither ignore file contains an exception.

| Tool | Rule | Decision | Reason |
|---|---|---|---|
| trivy | CVE-2025-62727 | fix | The original image installed Starlette 0.47.3, affected by Range header denial of service; src/requirements.txt now pins Starlette 1.10.0 with compatible FastAPI 0.162.7. The rebuilt image passes the Trivy gate. |
| trivy | CVE-2026-48818 | fix | Starlette 0.47.3 was below the 1.1.0 fix for StaticFiles UNC-path SSRF and credential theft. Pinning Starlette 1.10.0 removes this finding instead of relying on the unused StaticFiles path. |
| trivy | CVE-2026-54283 | fix | Starlette 0.47.3 was below the 1.3.1 fix for ignored form limits and denial of service. Starlette 1.10.0 contains the fix; the rebuilt runtime has no remaining fixable HIGH/CRITICAL findings. |
| semgrep | dockerfile.security.missing-user.missing-user | accept | Dockerfile currently runs as root, as the scanner correctly reports. Accept this for the isolated teaching deployment until 2026-11-28; it is not privileged and has no Docker socket. Before production, add a runtime user and validate ownership and migration of the /data named volume. |
| semgrep | python.lang.security.audit.dynamic-urllib-use-detected.dynamic-urllib-use-detected | false-positive | At src/main.py:1547, /kb/search builds the URL from the operator-controlled KB_INDEX_URL and urllib.parse.urlencode of q. A caller cannot select a file scheme or another host through q. This assessment assumes trusted deployment configuration and a trusted knowledge-base upstream. |

The five attested SARIF files were downloaded unchanged from canary run
[`43615289453`](https://github.com/michalpotapiuk/itsm-2026-potapiukmichal/actions/runs/43615289453).
Their source commit is `215a6dd8e1666a7d7573890023c51272b1e2766a`, whose only changes from
`08965c696eaf1b750416cc77aad3c87da465feb6` are the checker-generated canary files. The parent run
passed every gate; the canary failed both `deps` and `secrets`, while its build and image still passed.
Both image attestations and every SARIF attestation were independently verified with `gh attestation verify`.

## Bake-off

The labels were revealed on SARIF receipt #409 only after the five scanner reports had been committed
and receipted. `bakeoff.json` is the unedited stdout of
`python3 -S -E bakeoff.py --labels bakeoff/labels.json bakeoff/sarif/*.sarif`.
There are nine labelled defects. The counting unit is a defect, not an advisory or a SARIF result:
several CVEs for the same labelled package still contribute only one TP.

| Detector | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| gitleaks | 2 | 0 | 7 | 1.0000 | 0.2222 | 0.3636 |
| grype | 2 | 0 | 7 | 1.0000 | 0.2222 | 0.3636 |
| osv-scanner | 2 | 0 | 7 | 1.0000 | 0.2222 | 0.3636 |
| semgrep | 4 | 2 | 5 | 0.6667 | 0.4444 | 0.5333 |
| trivy | 3 | 0 | 6 | 1.0000 | 0.3333 | 0.5000 |

I would keep gitleaks and Trivy as blocking gates. On this set they produced no false positives,
and they made the canary red while the same gates passed on its parent. Gitleaks found the backup
and GitHub credentials; Trivy found the GitHub credential and both vulnerable dependencies. The
dependency gate uses Trivy's vulnerability scan, so the credential match contributes to the measured
Trivy score but does not itself trigger that gate. Grype and OSV-Scanner each found the same two
dependency defects as Trivy. Their additional advisory records do not mean they detected more
defects, and neither adds a distinct detected defect on this particular set. I would retain them
as reporting tools to compare advisory databases rather than add redundant blocking notifications.

Semgrep has the best single-tool recall here, 0.4444, finding four application defects that the
other tools miss. However, its precision is 0.6667: two distinct false positives accompany four detected
defects. In `columns.py`, the SQL column is selected from a fixed allow-list
and the status value is bound separately. In `email_render.py`, disabling HTML escaping is intentional
for plain-text notification templates. These two decoys explain why I would keep the general
`p/default` rules reporting-only until individual rules have been reviewed in this service's context.
Its four true positives cover password hashing, shell injection, certificate verification and unsafe
deserialization; a dependency scanner or credential recognizer cannot substitute for that coverage.

Together the five tools found eight of the nine defects. None matched C04, the hard-coded JWT signing
secret in `config/jwt_secret.py`; this is the only all-tool miss, so there is no basis to claim several
misses share a pattern. A credential detector's failure to recognize a format does not establish that
the credential is safe. Likewise, a green image, a public SBOM and valid provenance attestations
establish build evidence, not absence of flaws. The whole-set recall denominator includes defect
classes outside each specialized scanner's scope, so gitleaks' 0.2222 recall is not a secret-only recall.
Finally, these are deliberately seeded defects and decoys in one small set: their recall is an upper
bound for operational expectations, not a production effectiveness estimate. I would monitor actionable
false positives and missed incidents before expanding the gates.
