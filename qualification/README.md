# MYGEN readiness qualification

## Scope and evidence

This packet evaluates the read-only dashboard's software integration with
Cloudflare Workers and Supabase. It does not evaluate clinical validity or
laboratory performance. Synthetic metadata is used throughout. A passing
smoke test does not establish TRL 5 for the full clinical product.

Run from the repository root:

```bash
node --test cloudflare/test-*.mjs
node qualification/qualify.mjs --output qualification/evidence/local.json
node qualification/qualify.mjs \
  --live https://mygen-dashboard-demo.clinicalbridge-hub.workers.dev \
  --output qualification/evidence/live-attempt.json
```

The live command sends only public demo credentials and read-only requests.
It also checks that a POST to a read-only endpoint is denied. Run against
the dedicated demo deployment only. The command exits nonzero if any check
fails. Evidence includes UTC time, runtime, local Worker SHA-256 and results.
The optional `--revision` labels the source revision supplied by the operator.

The recorded live run passed health, access denial, demo login and analytics
for 7, 30 and 90 days. The Worker module downloaded through the Cloudflare
Workers API was independently hashed during this session and matched the
local SHA-256 in the evidence. This identifies the code at the time of
inspection. It does not attest future deployments or database contents.

## Proposed acceptance gates

| Gate | Evidence required | Current state |
| --- | --- | --- |
| Integrated software | Fixture tests and live smoke checks | Passed for read-only demo |
| Tenant boundary | Regression tests on Python API, independent assessment of deployed system | Regression tests passed locally, independent assessment pending |
| Representative environment | Lab-approved configuration, workload and observed results | Pending |
| Reliability | Repeated tests against agreed availability, latency and error targets | Pending |
| Privacy and security | Independent review, remediation and signed acceptance | Pending |
| Clinical validity | Separate specialist-led validation and documented sign-off | Pending |

The Python API tests cover a separate implementation and do not establish
tenant isolation for the public Worker demo. Its public token is a demo
convenience and must never protect patient information.

## Laboratory acceptance record

A lab representative and the project owner should agree on the intended use,
scope, environment, synthetic workload, pass thresholds and stop conditions
before the pilot. Record actual measurements, exceptions and remediation
against those agreed thresholds. Use the template in `lab-acceptance.md`.
No patient data is required for this software exercise. Any clinical study
requires its own approvals and specialist-led protocol.

TRL 5 requires documented validation in a relevant environment. Keep the
assessment provisional until the representative lab accepts the evidence.

The Dashboard qualification GitHub Actions workflow runs fixture checks on
relevant pushes or manual dispatch and uploads the evidence file. Live checks
remain an explicit operator action. The recorded Python regression result is
in `evidence/python-regression.json`; the observed deployed module hash is in
`evidence/deployment-hash.json`.
