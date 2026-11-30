# Phase 8 — Centralized logging evidence

Validated on the existing `kind-k8slab` cluster on 2026-11-30.

- PR #20 passed CI and merged at `7b07ff1`. Argo CD deployed Loki 3.7.10
  and Alloy v1.22.0 from the pinned chart and image references.
- The logging Applications were Synced and Healthy. Loki's 2 GiB claim
  bound to the default local storage class.
- The collector service account could read Pod logs in `reliability` and
  was denied the same request in `monitoring`.
- Grafana reported the Loki datasource healthy and loaded all three
  panels. Both saved stream queries returned records, and the 5xx trend
  returned time series for two API Pods.

## Request correlation

The first attempt supplied a synthetic external request ID. The lab
Gateway replaced it. The repeated test captured the response IDs for
12 normal calls and one deliberately failing call. Loki returned all
13 matching completion events across API Pods `api-5555b4fd67-hchqb`
and `api-5555b4fd67-lhf7z`.

The failing response contained `intentional_failure` and HTTP 500.
Filtering by response ID `232a373e-4872-49f4-bf1e-2303d84ebcab` found
the matching completion event on `api-5555b4fd67-lhf7z`,
with route `/api/v1/work`, status 500, and duration 1.039 ms. This shows
how to locate the exact failing call behind a service with multiple replicas.

The 24-hour retention is configured. Expiration was outside this live test.
