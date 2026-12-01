# Phase 10 — Autoscaling and workload resilience

Status: Complete. Last validated on the existing kind cluster on 2026-12-01.
See [live results](10-autoscaling-and-resilience-evidence.md).

Metrics Server provides current CPU and memory usage to Kubernetes through
`metrics.k8s.io`. The API HPA uses CPU utilization relative to the CPU request.
With a 50 millicore request and a 50% target, the HPA aims for roughly 25
millicores of average CPU use per API Pod. The 500 millicore CPU limit can
cause throttling, while reaching the memory limit can cause an OOM kill.
Prometheus is still available for historical metrics.

The API starts with two replicas and scales up to four. Argo ignores only
the API Deployment replica count during comparison and sync, leaving HPA in
charge. Scale-down keeps the highest recommendation in a 60-second window
and removes at most one replica every 30 seconds. The API retains hostname
topology spread across the workers. During a rolling update, it preserves
the current available count and can surge by one. A five-second preStop
delay gives the dataplane time to remove the terminating endpoint before
the process receives its termination signal.

## 1. Verify metrics

Argo installs the pinned Metrics Server Helm chart 3.13.1 in `kube-system`
under a dedicated AppProject. The chart uses Metrics Server 0.8.1. The
`--kubelet-insecure-tls` flag accommodates kind's local kubelet certificates.
Use verified kubelet certificates in production.

```bash
kubectl --context kind-k8slab get apiservice v1beta1.metrics.k8s.io
kubectl --context kind-k8slab top pods -n reliability
kubectl --context kind-k8slab -n reliability get hpa,pdb
```

## 2. Exercise the HPA

Watch the HPA in one terminal:

```bash
kubectl --context kind-k8slab -n reliability get hpa/api -w
```

Run three minutes of normal requests at 80 requests per second from the
repository root:

```bash
k6 run monitoring/phase10-load.js
```

Record the replica count at baseline, under load, and after recovery.
Allow time for fresh CPU samples, startup probes, and the scale-down window.
If your hardware needs more traffic, set `PHASE10_RPS` up to 240.

## 3. Test one voluntary disruption

At the two-replica baseline, check the PDB and choose one Ready API Pod.
Keep a browser request or a loop against `/health/ready` running while
you submit an eviction. Use the eviction API so Kubernetes checks the PDB.

```bash
kubectl --context kind-k8slab -n reliability get pdb/api
kubectl --context kind-k8slab -n reliability get pods -l app.kubernetes.io/name=reliability-api -o wide
API_POD=REPLACE_WITH_READY_API_POD
printf '{"apiVersion":"policy/v1","kind":"Eviction","metadata":{"name":"%s","namespace":"reliability"}}\n' "$API_POD" \
  | kubectl --context kind-k8slab create --raw "/api/v1/namespaces/reliability/pods/$API_POD/eviction" -f -
kubectl --context kind-k8slab -n reliability rollout status deploy/api
```

The PDB requires one API Pod to stay available during voluntary eviction.
It cannot prevent a node failure, and direct Pod deletion bypasses it.
This exercise verifies a single API disruption. Redis remains a single
lab dependency.

References: [Horizontal Pod Autoscaling](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)
and [Pod disruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/).
