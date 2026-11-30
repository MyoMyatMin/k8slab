# Phase 8 — Centralized logging with Loki

Status: Complete. Last validated on the existing kind cluster on 2026-11-30.
See [live results](08-logging-with-loki-evidence.md).

## What changes

The API already writes a JSON completion event to stdout. Alloy watches the
API Pods in `reliability`, reads their container logs through the Kubernetes
API, and pushes them to Loki. Grafana queries Loki through its datasource.
You can search one place when requests land on different replicas.

| Component | Job in the lab |
|---|---|
| Alloy | Discover API Pods, follow their logs, and attach Kubernetes labels. |
| Loki | Index stream labels, retain log lines, and answer LogQL queries. |
| Grafana | Show logs beside the Prometheus metrics from Phase 7. |

The lab sets indexed labels for `namespace`, `app`, and `pod`. Request IDs remain in
the JSON payload because a unique label value per request would create a new
Loki stream for each request. The Pod label helps distinguish replicas and
changes when a Pod is replaced.

## 1. Check the prerequisites

```bash
kubectl --context kind-k8slab -n argocd get applications
kubectl --context kind-k8slab get storageclass
curl -fsS http://reliability.localhost:8080/health/ready
```

Use the existing Phase 7 cluster and Grafana credentials. The Loki community
chart is pinned at 18.13.8 with Loki 3.7.10. The Alloy chart is pinned at
1.11.1 with Alloy v1.22.0. Both container images use immutable digests.

## 2. Review what Argo deploys

- The `loki` Application installs one StatefulSet with TSDB and a 2 GiB local
  claim. The compactor applies a 24-hour retention policy asynchronously.
  The claim helps survive Pod replacement on the same cluster. A cluster
  rebuild loses the logs. Retention controls age and is separate from disk
  capacity.
- The `alloy-logs` Application installs one collector. Its service account
  can watch Pods and read Pod logs only in the `reliability` namespace.
  The discovery filter keeps the API container. The collector uses the
  Kubernetes API and needs no host log mounts.
- `monitoring-config` provisions the Loki datasource and versioned dashboard.
  The Loki service is internal. A NetworkPolicy permits TCP 3100 from
  Alloy and Grafana. Loki uses lab-only, single-tenant operation without
  built-in authentication. Production needs a separately designed auth
  boundary, storage, and availability plan.

After merging the manifests, inspect:

```bash
kubectl --context kind-k8slab -n argocd get applications
kubectl --context kind-k8slab -n monitoring get pods,pvc
kubectl --context kind-k8slab -n monitoring logs deployment/alloy-logs --tail=30
```

## 3. Generate a correlated request

Send several normal requests, then one deliberate application error. The
Gateway can distribute them across both replicas. Copy the `x-request-id`
header from the HTTP 500 response. Envoy can replace an incoming request ID,
so use the returned ID for correlation.

```bash
for attempt in 1 2 3 4 5 6 7 8; do
  curl -fsS http://reliability.localhost:8080/api/v1/work
done
curl -i 'http://reliability.localhost:8080/api/v1/work?fail=true'
```

## 4. Find and explain the error

Use the Phase 7 Grafana port-forward. Open **K8s Lab / Reliability Logs**
for the saved dashboard panels, or open **Explore** and select **Loki** to
run the request-ID lookup. Use the last 15 minutes and substitute your ID.

```logql
{namespace="reliability",app="reliability-api"} |= "request_complete"
  | json | __error__="" | request_id="REPLACE_WITH_LAB_REQUEST_ID"
```

The matching event identifies the Pod that handled that request. Clear the
request-ID filter and use the `pod` labels to see events from both replicas.
Filter the log stream to errors with:

```logql
{namespace="reliability",app="reliability-api"} |= "request_complete"
  | json | status_code >= 500 | __error__=""
```

Match the error response's request ID to the completion event. The
`route` and `status_code` fields identify the failed API call, and
`duration_ms` reports its duration. The response body identifies
`intentional_failure`. Use the dashboard link to Phase 7 metrics and
compare the same time range. Prometheus shows aggregate 5xx behavior.
Loki gives you the individual event and the replica that handled it.

## 5. Diagnose missing logs

Start with `kubectl logs` to confirm the API printed the event. Then check
Alloy's Pod discovery and Pod-log permissions, and check Alloy's push errors.
If the push succeeds, verify the datasource and explore the stream with the
label selector alone before narrowing the time range or filtering JSON fields.
Expect a short delay between the app response and the centralized log entry.

References: [Alloy Kubernetes log source](https://grafana.com/docs/alloy/latest/reference/components/loki/loki.source.kubernetes/),
[Loki retention](https://grafana.com/docs/loki/latest/operations/storage/retention/),
and [LogQL](https://grafana.com/docs/loki/latest/query/).
