# Phase 9 — Alerting evidence

Validated on the existing `kind-k8slab` cluster on 2026-11-30.

- PR #22 passed the required checks and merged at `4a395d7`. Argo CD
  deployed Alertmanager 0.35.0 and the local webhook receiver.
- `promtool check rules` accepted all seven rules. Prometheus initially
  reported all seven inactive with healthy evaluations, and reported an
  active Alertmanager endpoint after configuration reload and discovery.
- The live exercise used the existing two-minute k6 workload. Prometheus
  reported both the error and latency alerts pending, then firing.
- Alertmanager sent `K8sLabAPIHighErrors` to `lab-critical` with severity
  critical and `K8sLabAPIHighLatency` to `lab-warning` with severity warning.
  The receiver recorded service `reliability-api`, namespace `reliability`,
  the rule summaries, and links to the matching runbook sections.
- k6 completed 188 iterations and passed 564 of 564 response checks. It
  expected one deliberate 500 per iteration.
- Once load stopped and the rate window cleared, Alertmanager delivered
  resolved notifications on both routes with the same labels and runbooks.
  The Prometheus active alert list no longer included either test alert.
- The other five alerts were validated and loaded without firing them.
  The inhibition rule was configured, but the exercise did not simulate
  a complete API scrape outage to test it.
