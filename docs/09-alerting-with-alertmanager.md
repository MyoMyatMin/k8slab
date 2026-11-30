# Phase 9 — Alerting with Alertmanager

Status: Complete. Last validated on the existing kind cluster on 2026-11-30.
See [live results](09-alerting-with-alertmanager-evidence.md).

## What changes

Prometheus evaluates the API rules every 15 seconds. When an expression
first matches, the alert is pending. If it continues matching for the
configured `for` duration, Prometheus marks it firing and sends it to
Alertmanager. Alertmanager groups alerts by name, namespace, and service.
It sends critical and warning notifications to separate endpoints of the
same local receiver, which prints selected fields as JSON.

The lab sends firing and resolved notifications locally. No account,
webhook secret, cloud service, or external notification is required.
The receiver keeps only Pod stdout. Alertmanager groups repeated
notifications, and a critical API availability alert inhibits API warnings
with the same namespace and service. Inhibition suppresses notifications.
The affected alert can still be firing in Prometheus.

## 1. Confirm the setup

```bash
kubectl --context kind-k8slab -n argocd get applications
kubectl --context kind-k8slab -n monitoring get prometheusrules,alertmanagers
kubectl --context kind-k8slab -n monitoring rollout status deploy/alert-receiver
```

The monitoring stack uses the Phase 7 pinned kube-prometheus-stack chart.
The seven lab rules live in the monitoring-config Application. Only the
`lab=k8slab` warning and critical rules route to the local receiver.

## 2. Trigger and resolve two alerts

Open the Prometheus Alerts tab with a local port-forward:

```bash
kubectl --context kind-k8slab -n monitoring port-forward \
  svc/monitoring-kube-prometheus-prometheus 9090:9090
```

In another terminal, watch the receiver:

```bash
kubectl --context kind-k8slab -n monitoring logs deployment/alert-receiver -f
```

From the repository root, run the existing bounded workload:

```bash
k6 run monitoring/phase7-load.js
```

The intentional failures should raise the critical error alert. The delayed
work should raise the latency warning. Use `http://127.0.0.1:9090/alerts`
to observe state, and verify the receiver emits both routes with the correct
labels, summary, and runbook URL. After k6 ends, give the one-minute rate
window and Alertmanager grouping interval time to clear. Confirm both
resolved notifications. Open the Phase 8 logs dashboard to identify the
deliberate errors behind the aggregate signal.

## Runbooks

### Availability

Check Prometheus targets first. Compare the API's EndpointSlices and Pod
readiness with an independent request to the Gateway health endpoint.
Failed scrapes may indicate a discovery, policy, or application outage.

### Errors

Compare the 5xx numerator and total request rate in Grafana. Check Loki
completion events for status 500 and their request IDs. Check whether the
bounded failure exercise or a dependency failure explains the errors.

### Latency

Compare request volume and per-route p95 with CPU and dependency metrics.
Inspect slow request durations in Loki. The 300 ms lab threshold uses
histogram interpolation, so the estimate can exceed a 250 ms injected delay.

### CPU

Compare CPU usage with the configured limit and inspect throttling before
changing the limit. Identify whether the pressure affects one Pod or both.

### Memory

Compare working set to the container limit and inspect Pod events and last
termination state for OOM kills. Check whether usage rises over time.

### Crash loop

Inspect Pod events, the last termination reason, and previous container logs:
`kubectl --context kind-k8slab -n reliability logs POD --previous -c api`.

### Replicas

Compare Deployment desired and available replicas. Inspect rollout events,
Pod readiness, resource limits, and scheduling constraints.

References: [Prometheus rules](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/)
and [Alertmanager routing](https://prometheus.io/docs/alerting/latest/configuration/).
