# Phase 7 — Metrics and dashboards evidence

Validated on `kind-k8slab` on 2026-11-30 with kube-prometheus-stack 93.2.2.
The stack is pinned to chart digest
`sha256:2941e5a27c9b0df77ed1cb34fb0a41555b3b08b45b11a27fd40ef92f000d6cce`.

## Deployment and scraping

- PRs #16–#18 passed required CI and merged. The root reconciled the two
  monitoring Applications. Both reached Synced and Healthy.
- The optional CoreDNS Service would have written to `kube-system`.
  Disabling the scrape kept the AppProject boundary intact.
- The operator's initial Pod waited for a webhook TLS Secret. Disabling its
  unused TLS listener let it start and create the Prometheus StatefulSet.
- Grafana loaded all six panels from Git and listed 16 chart-provisioned
  Kubernetes dashboards. Its Prometheus datasource returned two
  `up{job="k8slab-api"}` series with value 1, one per API Pod.

## Measurements during bounded load

Two virtual users sent one visits request, one 250 ms work request, and one
deliberate HTTP 500 per iteration.

k6 completed 190 iterations and 570 requests with 570 of 570 status checks
passing. It counted the deliberate 500 as expected. Prometheus still counted
that response in the application's 5xx share. k6 measured a 257 ms direct
p95 across all requests. The work panel uses a per-route, bucket-based
estimate, so the figures measure different samples in different ways.

| Signal | Observed snapshot | Interpretation |
|---|---|---|
| Request rate | 1.01 visits/s and 2.02 work requests/s | Work receives both delayed and deliberately failing calls. |
| HTTP 5xx share | 33.33% | Roughly one failure out of every three generated API requests. |
| Estimated p95 | 6.5 ms for visits and 477 ms for work | The work endpoint includes deliberate delay. Its histogram estimate can exceed 250 ms because it interpolates in the 250–500 ms bucket. |
| API CPU relative to limit | 1.88% | Low CPU demand during this run. The async delay can raise latency while consuming little CPU. |
| Ready API Pods | 2 | Both API Pods reported Ready under load. |
| Available API replicas | 2 | The Deployment maintained both replicas. |

All six queries still returned data after the run. The Gateway returned
HTTP 404 for public `/metrics`, while the two internal scrape targets were up.
