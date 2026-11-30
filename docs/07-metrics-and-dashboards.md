# Phase 7 — Metrics and dashboards

Status: Complete. Last validated on the existing kind cluster on 2026-11-30.
See [live results](07-metrics-and-dashboards-evidence.md).

## What you are measuring

Phase 2 added counters and a latency histogram to FastAPI. Prometheus now
scrapes each API Pod every 15 seconds through the ServiceMonitor. The
ServiceMonitor selects the API Service by label and uses its named `http`
port to discover individual Pod endpoints. Calico allows the monitoring
Prometheus Pods to reach the API on port 8000. The existing Gateway still
keeps `/metrics` off the public app route.

Prometheus stores each metric name and distinct label set as a time series.
`rate()` converts a counter into events per second. The histogram buckets
let Prometheus estimate p95 across both replicas. Keep labels bounded
by using route templates and status codes. Request IDs belong in logs.

The monitoring stack also collects kubelet container metrics and
kube-state-metrics. They answer different questions: actual CPU activity
and Kubernetes object state, respectively. Grafana queries Prometheus and
loads the versioned dashboard from a labeled ConfigMap.

## 1. Check the existing cluster

```bash
kubectl --context kind-k8slab get nodes
kubectl --context kind-k8slab -n argocd get applications
curl -fsS http://reliability.localhost:8080/health/ready
```

Keep the existing Phase 6 cluster. The lab chart is kube-prometheus-stack
93.2.2, pinned by OCI digest in the monitoring-stack Application. Prometheus
uses ephemeral storage, with two days or 2 GB of retention. A replacement
Prometheus Pod can lose history. Alertmanager is reserved for a later phase.
Scheduler, controller-manager, etcd, and kube-proxy scrapes are disabled
because this lab does not expose their metrics endpoints.
The chart's CoreDNS scrape is also disabled because it creates a Service
in `kube-system`. The AppProject keeps writes out of that namespace.
Operator admission webhooks and their TLS listener are disabled together
for this local lab. The operator can then start without a webhook Secret.

## 2. Prepare Grafana authentication

Create the monitoring namespace and the Grafana credential once, on the lab
context. The chart references this Secret. Keep the generated password
outside Git.

```bash
kubectl --context kind-k8slab create namespace monitoring --dry-run=client -o yaml \
  | kubectl --context kind-k8slab apply -f -

if ! kubectl --context kind-k8slab -n monitoring get secret monitoring-grafana-admin >/dev/null 2>&1; then
  grafana_password="$(openssl rand -hex 24)"
  printf 'admin-user=admin\nadmin-password=%s\n' "$grafana_password" \
    | kubectl --context kind-k8slab -n monitoring create secret generic monitoring-grafana-admin --from-env-file=/dev/stdin
  unset grafana_password
fi
```

## 3. Let Argo CD deploy the stack

Merge the GitOps files to `main`. The existing root Application creates
`monitoring-stack` for the chart and `monitoring-config` for the
ServiceMonitor and dashboard. The monitoring config can retry while the
operator CRDs are registering.

```bash
kubectl --context kind-k8slab -n argocd get applications
kubectl --context kind-k8slab -n monitoring get pods,services,servicemonitors
```

## 4. Open Grafana and run the comparison

In one terminal, start a local port-forward:

```bash
kubectl --context kind-k8slab -n monitoring port-forward svc/monitoring-grafana 3000:80
```

Open `http://127.0.0.1:3000`. Sign in as `admin` using the value of the
`admin-password` key in the local Secret. Retrieve it privately:

```bash
kubectl --context kind-k8slab -n monitoring get secret monitoring-grafana-admin \
  -o jsonpath='{.data.admin-password}' | base64 --decode
```

Open **K8s Lab / Reliability API**. From the repo root, run the bounded lab
traffic and give Prometheus at least two scrapes to see the change:

```bash
k6 run monitoring/phase7-load.js
```

Compare request rate, 5xx share, approximate p95 by route, API CPU relative
to its configured limit, Ready API Pods, and available API replicas. CPU
relative to limit is a saturation proxy. An async 250 ms wait can increase
latency with very little CPU pressure. The test sends one deliberate 500
per three API calls, so the 5xx share should approach one third in a window
dominated by this traffic. Histogram bucket boundaries affect the p95 estimate.

For the cluster view, open **Kubernetes / Compute Resources / Namespace
(Pods)** and select `reliability`.

## 5. Verify and diagnose

- `up{job="k8slab-api"}` should return two series at 1. A missing series
  points to discovery or selection. A present series at 0 points to a failed
  scrape. Inspect the Prometheus targets page for the scrape error.
- If the ServiceMonitor is missing, check the monitoring-config Application
  and CRD establishment. If both targets time out, check the monitoring Pod
  labels against the Calico allow policy.
- A 5xx panel can show no data when there is no API traffic. The denominator
  filters out zero traffic windows.
- Compare Ready Pods with available replicas. A rollout can briefly change
  these counts independently of request latency.

References: [chart](https://github.com/prometheus-community/helm-charts/tree/kube-prometheus-stack-93.2.2/charts/kube-prometheus-stack),
[Prometheus Operator API](https://prometheus-operator.dev/docs/api-reference/api/),
and [PromQL functions](https://prometheus.io/docs/prometheus/latest/querying/functions/).
