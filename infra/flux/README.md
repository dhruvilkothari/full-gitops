# Flux learning log

## 1. Install Flux

The existing Flux installation was removed from `kind-lab` to start this lab.
The Helm releases and application workloads were preserved.

Install the controllers from WSL

```bash
flux install --context=kind-lab
flux check --context=kind-lab
kubectl --context=kind-lab get pods -n flux-system
```

The four controllers were confirmed running.

## 2. Connect GitHub

`git-repository.yaml` defines the `full-gitops` GitRepository. Source Controller
fetches the `main` branch approximately once per minute and stores an artifact
for other Flux controllers to use. This step alone does not deploy the app.

From WSL, apply the manifest once

```bash
cd /mnt/d/Devops
kubectl --context=kind-lab apply -f infra/flux/git-repository.yaml
kubectl --context=kind-lab get gitrepositories -n flux-system
```

Inspect details if it is not ready

```bash
kubectl --context=kind-lab describe gitrepository full-gitops -n flux-system
```

The observed result was `READY=True` for `full-gitops`, with revision
`main@sha1:af209f5ddc8f91ba744b26519daae6f7124bd6a2`.
This confirms Source Controller fetched the repository.

## Next steps

The manifests under `clusters/fastapi-local` are prepared for a later step.
They have not been applied as part of this exercise. After reviewing the
Kustomization and HelmRelease, we will connect them to this Git source and
observe changes to the chart values after a Git push.

## 3. Connect the Kustomization and HelmRelease

The GitRepository is ready. The Kustomization reads
`clusters/fastapi-local` from Git and applies the HelmRelease. The HelmRelease
uses the chart in `infra/fastapi-task-api` and targets the existing
`fastapi-task-api` release in `fastapi-local`.

First commit and push the Flux manifests and intended chart values to main.
Review unrelated application changes separately.

After the GitRepository has fetched the new revision, apply the Kustomization
once from WSL

~~~bash
kubectl --context=kind-lab apply -f clusters/fastapi-local/sync.yaml
kubectl --context=kind-lab get kustomizations,helmreleases -n flux-system
helm status fastapi-task-api -n fastapi-local
kubectl --context=kind-lab get pods -n fastapi-local
~~~

The HelmRelease is reconciled by Helm Controller. Check readiness and the
release history before changing replicas. Avoid manual Helm upgrades while
Flux manages the release.

To test reconciliation, edit `replicaCount` in
`infra/fastapi-task-api/values.yaml`, commit and push, then watch

~~~bash
kubectl --context=kind-lab get pods -n fastapi-local -w
~~~

### First reconciliation observation

The user observed HelmRelease `fastapi-task-api` running an upgrade and
Helm revision 13 in `pending-upgrade`, with chart revision
`0.1.0+f08191a11941`. New Pods were starting while an older Pod remained
ready. Completion has not yet been confirmed.

Check with

~~~bash
kubectl get kustomizations,helmreleases -n flux-system
helm history fastapi-task-api -n fastapi-local
kubectl rollout status deployment/fastapi-task-api -n fastapi-local
~~~
