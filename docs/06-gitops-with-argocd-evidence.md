# Phase 6 — GitOps lab evidence

Validated on the existing local `kind-k8slab` cluster on 2026-11-30.
Argo CD ran at v3.5.4 with Kubernetes v1.37.0 and Envoy Gateway v1.9.2.
The pinned CLI reported `v3.5.4+d6d5b24`.

## Bootstrap and ownership

- kind and Calico were already healthy. Calico remains a bootstrap dependency because Argo CD needs Pod networking.
- The pinned bootstrap installed Argo CD. The repo server, API server, and application controller rolled out successfully. Both GitOps Kustomizations rendered and passed server dry-run.
- The root Application tracked `main` and created the project and three child Applications. The project limited the allowed Git and OCI sources, destination namespaces, and cluster resource kinds.
- PR #11 merged at `bb778e3`. The root and reliability Applications reconciled that revision. The two Envoy Applications resolved the v1.9.2 charts to OCI digests.
- A manual Envoy controller sync recorded the tracking annotation on its Deployment. The obsolete `eg` Helm release Secret was removed after that check. The Gateway still returned ready with Redis up.
- An explicit client-side sync of the large Envoy CRDs failed the annotation size limit. A retry with server-side apply explicitly set on the sync operation succeeded. The managed fields of the EnvoyProxy CRD show `argocd-controller` using `Apply`.

## Delivery, drift, and isolation

- Required CI exposed critical findings in the API image's bundled pip dependency and the frontend image's Brotli package. The API image now removes pip after installing its locked runtime dependencies, and the frontend installs fixed Brotli before switching to its non-root user. Both required checks passed.
- PR #12 merged at `76b710f` with the rebuilt image digests and the CRD sync options. Argo CD deployed the revision from Git. The Gateway returned `phase-6-gitops` from `/health/live`, and the temporary `gitops-prune-marker` ConfigMap appeared.
- With two frontend replicas available at baseline, the lab patched the live replica count to one. Argo CD restored the Git-declared count of two, and Kubernetes reported a successful rollout.
- From a frontend Pod, `api.reliability.svc.cluster.local` resolved, but the direct connection to port 8000 timed out. The same application remained reachable through the Gateway.

## Prune and rollback

- PR #13 merged at `5688a80`. Argo CD removed the marker after it disappeared from the overlay. The API then served `phase-6-rollback-demo`.
- PR #14 merged at `9c92f74` and reverted only the temporary version commit `2293263`. Argo CD reconciled the revert from Git and `/health/live` returned `phase-6-gitops` again.
- Final checks showed all four Applications Synced and Healthy, the dashboard returning HTTP 200, Redis up, and the marker absent. The API and frontend each had two ready replicas running their repaired pinned images.

## Workstation observations

The pinned Argo CD client check passed using a temporary download. The broader
host check reported OrbStack 2.2.5 versus the Phase 1 pin of 2.2.3 and 21 GiB
free versus the 40 GiB cluster-creation threshold. The existing cluster was
healthy throughout the GitOps exercises.

## Review answers

1. Desired state comes from the rendered source, and live state comes from the Kubernetes API. Sync compares the two. Health evaluates runtime status.
2. An exact Deployment spec can still produce failing Pods.
3. A live replica-count change can differ from Git while one replica still serves requests.
4. The controller and its first Application must exist before Argo can reconcile the repository.
5. Calico provides the Pod network Argo CD needs to run.
6. The root manages the AppProject and child Applications. It starts in the built-in project because it creates the dedicated one.
7. The AppProject limits source URLs, destination namespaces, and allowed cluster-scoped resource kinds.
8. Separate Applications let the CRDs use server-side apply and their own prune policy.
9. Argo renders Helm templates and applies the resulting manifests. A second lifecycle owner could overwrite or delete those resources.
10. Automated sync applies changes. Pruning removes objects deleted from desired state. Self-healing corrects drift in live state.
11. It guards against automated deletion of all managed objects when a source renders empty.
12. The resources finalizer enables cascading deletion of an Application's managed resources.
13. A root tracking `main` reads the files merged into that branch.
14. Match the Argo sync revision to the Git commit and verify the rollout and application version.
15. Tracking identifies the Application that manages a live resource. History identifies the revision and timing of a deployment.
16. Gateway references can resolve while the referenced workload has no ready endpoints.
17. Reverting Git changes the desired state that Argo repeatedly reconciles.
18. Check source and render conditions first, then project policy and sync errors. Inspect live Pod and rollout health after a successful sync.
19. Defaulted fields, mutations, controller-written fields, and other writers can create a persistent diff.
20. Production needs tested version compatibility, HA and failure-domain planning, SSO and RBAC, protected promotion, and a documented bootstrap recovery path.
