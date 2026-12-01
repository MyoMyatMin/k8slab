# Phase 10 — Autoscaling and resilience evidence

Validated on the existing `kind-k8slab` cluster on 2026-12-01.

- PR #24 passed required CI and merged at `948a18c`. The first CI run
  flagged a partial standalone Kustomize patch as a complete workload.
  The inline patch retained the existing security context in the rendered
  Deployment and passed the same scanning gate.
- Metrics Server reported CPU and memory for the reliability Pods.
  The API HPA was active and held the two-replica baseline at 22% CPU
  utilization against a 50% target.
- Under the 120 requests/second workload, observed CPU utilization
  rose to 69% and then 297% of the CPU request. The HPA requested
  three and then four replicas. Four Pods became available, with two on
  each worker. Argo showed the reliability Application Synced and Healthy
  at four replicas.
- At 120 requests/second, all 21,592 sent requests returned HTTP 200.
  k6 dropped eight scheduled iterations, so the zero-drops threshold
  failed at that rate.
- The HPA returned to two after the first run. The repeat at 80
  requests/second reached four replicas again and passed all 14,400
  HTTP checks with zero dropped iterations. The lab uses 80 as the
  default profile.
- After the repeat run, HPA events showed scale-down from four to three
  and then two. A stabilization condition had held the higher count
  while the recent recommendations were still above the current need.
- At two replicas the PDB allowed one eviction. Kubernetes accepted the
  eviction with status 201 and replaced the selected API Pod. All 140
  requests to the Gateway's work endpoint returned HTTP 200 during the
  test window. The API recovered to two available replicas across both
  workers.
- This exercise tested one voluntary eviction on a healthy cluster.
  It did not simulate losing a worker or Redis.
