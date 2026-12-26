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

### Scaling exercise result

The user confirmed that changing `replicaCount` in Git and pushing it
successfully reconciled the FastAPI deployment through Flux.

## 4. Practice rollback with Git

Find the commit that changed only the replica count with `git log --oneline
-- infra/fastapi-task-api/values.yaml`. Inspect it with `git show <commit>`.
Use `git revert <commit>` and push the resulting commit to restore the earlier
value. Flux will reconcile the chart and Helm will create a new revision.

Verify with `kubectl get deployment -n fastapi-local` and
`helm history fastapi-task-api -n fastapi-local`.

### Rollback exercise result

The user confirmed completion of the Git revert exercise.

## 5. Flux image automation

The next exercise will explore ImageRepository, ImagePolicy, and
ImageUpdateAutomation. Jenkins currently publishes tags shaped like
`1.0.<build-number>-<commit>`. Flux can select a newer build and commit
the selected tag to the Helm chart values in Git. Review the tag policy and
existing deployment ownership before enabling automation.

### Install image controllers

The default Flux installation omits the image controllers. Install them in WSL

~~~bash
flux install --context=kind-lab \
  --components-extra=image-reflector-controller,image-automation-controller
kubectl --context=kind-lab get pods -n flux-system
flux check --context=kind-lab
~~~

Look for both new controllers to be Running. This step alone does not update
any Git files or image tags.

[Flux optional components](https://fluxcd.io/flux/installation/configuration/optional-components/)

### Discover FastAPI images

The image controllers were reported working. `image-repository.yaml` tells
Image Reflector Controller to scan Docker Hub every minute.

Run from WSL

~~~bash
cd /mnt/d/Devops
kubectl --context=kind-lab apply -f infra/flux/image-repository.yaml
kubectl --context=kind-lab get imagerepositories -n flux-system
kubectl --context=kind-lab describe imagerepository fastapi-task-api -n flux-system
~~~

Look for Ready=True and a successful scan. This step discovers tags only;
it does not change the deployed image. Commit and push the manifest and
Kustomization so Flux can manage them from Git.

### Select the newest Jenkins image

`image-policy.yaml` selects tags matching `1.0.<build>-<7-character-sha>`.
The filter extracts the build number and numerical ascending order selects
the largest value. This assumes one Jenkins job with increasing build numbers.

Run from WSL

~~~bash
cd /mnt/d/Devops
kubectl --context=kind-lab apply -f infra/flux/image-policy.yaml
kubectl --context=kind-lab get imagepolicies -n flux-system
kubectl --context=kind-lab describe imagepolicy fastapi-task-api -n flux-system
~~~

Look for Ready=True and the selected full image tag. Commit and push the
manifest and Kustomization to keep Git aligned. The policy selects a tag
without changing the chart or deployment.

### Mark the Helm image tag

In `infra/fastapi-task-api/values.yaml`, the image tag now has a Flux
setter marker:

~~~yaml
tag: "1.0.7-af209f5" # {"$imagepolicy": "flux-system:fastapi-task-api:tag"}
~~~

The marker identifies the namespace, ImagePolicy name and tag field.
It does not change the deployed image on its own. ImageUpdateAutomation
will use it to edit Git once write access and automation are configured.

Commit and push the marker and any pending image policy manifests. Review
the diff before committing.

### Prepare image update automation

`image-update-automation.yaml` points to the Git source and the chart directory.
Its `Setters` strategy updates the marked tag using the ImagePolicy.
It is deliberately suspended. No Git writes occur while suspended.

Before enabling it, arrange Git write access for the source and prevent Jenkins
from publishing a new image on infrastructure-only commits. Otherwise a Flux
image update can trigger a new Jenkins image, creating a feedback loop.
Review the destination branch and commit author before enabling.

Validate in WSL

~~~bash
cd /mnt/d/Devops
kubectl --context=kind-lab apply --dry-run=server -f infra/flux/image-update-automation.yaml
~~~

### Prevent Jenkins feedback loops

The root `Jenkinsfile` compares the current commit with the previous successful
build for changes under `Fastapi/`. The test, build and push stages run when
application files change. Infrastructure-only commits skip these stages.
The first build runs if there is no previous successful commit.

After pushing this change, check a build triggered by an infrastructure-only
commit. It should report `Build application: false`. Then change a FastAPI
file and check that the image is built and pushed.

The pipeline change has not yet been executed in Jenkins. Keep image update
automation suspended until the behavior is confirmed.

### Jenkins change detection verified

The user confirmed both outcomes in Jenkins

- Infrastructure-only changes reported `Build application: false` and skipped the image build.
- FastAPI changes reported `Build application: true`.

Image update automation remains suspended until Git write access is available
and the automation destination and rollback behavior have been reviewed.

### Automation readiness check

The live ImagePolicy selected `1.0.9-db8e678` and was Ready.
The ImageUpdateAutomation was suspended. The `full-gitops` GitRepository
had no secret reference, so Git write access has not been configured.
Automation remains paused pending an authorized Git write source and
review of the destination branch.

### Push destination decision

The user chose direct pushes to `main` for this lab. The automation manifest
already specifies `git.push.branch: main`. Keep it suspended until an
authorized write-enabled Git source is available. Direct pushes can deploy
a selected image without a review step.

### Image automation deferred

The lab will continue with manual image-tag updates in Git. ImagePolicy
can still report a selected tag. ImageUpdateAutomation remains suspended.
