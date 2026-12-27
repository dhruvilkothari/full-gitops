# Monitoring learning log

## Starting state

A read-only check of kind-lab found no Prometheus or Grafana deployments or
StatefulSets. Helm listed the FastAPI releases. No ServiceMonitors or
PrometheusRules were found.

## Learning sequence

1. Expose FastAPI HTTP metrics at /metrics.
2. Deploy kube-prometheus-stack through Flux and Helm.
3. Configure a ServiceMonitor to discover the FastAPI metrics endpoint.
4. Explore PromQL and build Grafana dashboards.
5. Add alert rules and configure Alertmanager notifications.

Keep image tags manual in Git while image automation is suspended.

## HTTP instrumentation

`Fastapi/app/metrics.py` adds an HTTP request counter and a duration histogram.
Labels include method, route template and status code. Metrics requests are
excluded from HTTP measurements to avoid counting scrapes.

~~~bash
curl http://localhost:8081/test
curl http://localhost:8081/metrics/
~~~

Look for `http_requests_total` and
`http_request_duration_seconds_bucket`. The histogram also exposes count
and sum series.

The local test suite passed with 4 tests, including the counter and histogram
check. One HTTP test-client deprecation warning remains.

### Local counter verification

The user observed `http_requests_total` with GET /test = 3 and GET /bye = 2,
both with status code 200. Counts are per running application process and
reset when that process restarts.

### Metrics code pushed

The Git revision `c38d159` contains the metrics changes. Flux fetched this
revision. At the time of checking, Docker Hub's latest matching build was
`1.0.9-db8e678` and the running Deployment still used `1.0.7-af209f5`.
The metrics image still needs a successful Jenkins publish and a manual
Helm values tag update.

## Deploy kube-prometheus-stack with Flux

The Flux Kustomization includes `infra/monitoring/kube-prometheus-stack`.
Its HelmRepository supplies chart packages from Prometheus Community.
The HelmRelease installs Prometheus, Grafana, Alertmanager and the
Prometheus Operator into the `monitoring` namespace. Helm stores the
release record in `flux-system`.

The chart is pinned to version `96.11.0`. The release allows the chart to
create or replace its CRDs, which are cluster-wide. Existing monitoring CRDs
were present in kind-lab, but no Prometheus or Grafana workloads were found.

Validate and publish from WSL

~~~bash
cd /mnt/d/Devops
kubectl --context=kind-lab kustomize clusters/fastapi-local > /dev/null
kubectl --context=kind-lab apply --dry-run=server -f infra/monitoring/kube-prometheus-stack/repository.yaml
kubectl --context=kind-lab apply --dry-run=server -f infra/monitoring/kube-prometheus-stack/release.yaml
git add clusters/fastapi-local/kustomization.yaml infra/monitoring
git commit -m "Deploy monitoring stack through Flux"
git push
~~~

After Flux fetches the commit, watch

~~~bash
kubectl --context=kind-lab get helmrepositories,helmreleases -n flux-system
kubectl --context=kind-lab get pods,svc -n monitoring
~~~

Open Grafana after its Service is ready

~~~bash
kubectl --context=kind-lab -n monitoring port-forward svc/monitoring-grafana 3000:80
~~~

Open http://localhost:3000. Keep the port-forward running. The stack needs
several pods and can consume substantial WSL memory.

Next, add a ServiceMonitor for the FastAPI Service. The Prometheus selector
is configured to discover ServiceMonitors across namespaces.

### Connect FastAPI to Prometheus

The monitoring HelmRelease is ready. The FastAPI Service has a named `http`
port and labels `app.kubernetes.io/name=fastapi-task-api` and
`app.kubernetes.io/instance=fastapi-task-api`.

`servicemonitor-fastapi.yaml` selects that Service in `fastapi-local` and
asks Prometheus to scrape `/metrics/` every 30 seconds. The ServiceMonitor
lives in `monitoring`, where the Prometheus instance can discover it.

Validate and publish

~~~bash
cd /mnt/d/Devops
kubectl --context=kind-lab apply --dry-run=server -f infra/monitoring/kube-prometheus-stack/servicemonitor-fastapi.yaml
git add infra/monitoring/kube-prometheus-stack infra/monitoring/README.md
git commit -m "Add FastAPI ServiceMonitor"
git push
~~~

Check the monitor after Flux reconciles

~~~bash
kubectl --context=kind-lab get servicemonitors -n monitoring
kubectl --context=kind-lab describe servicemonitor fastapi-task-api -n monitoring
~~~

The deployed FastAPI image must include HTTP instrumentation for
`http_requests_total` and `http_request_duration_seconds` to appear.

### Grafana access

The user confirmed successful Grafana login. Next, use Grafana Explore
with the Prometheus data source to query FastAPI request counts and latency.

### FastAPI Grafana dashboard

`kube-prometheus-stack/dashboard-fastapi.yaml` provisions a dashboard through
the Grafana sidecar. It uses the existing Prometheus data source and shows
request rate, p95 latency, 5xx error rate and requests over five minutes.

~~~bash
cd /mnt/d/Devops
git add infra/monitoring/kube-prometheus-stack infra/monitoring/README.md
git commit -m "Add FastAPI Grafana dashboard"
git push
~~~

After Flux reconciles, open Grafana Dashboards and search for
`FastAPI Task API`. Generate traffic to populate the charts.

### Dashboard verification

The user confirmed the FastAPI Task API dashboard is working in Grafana.

## Next exercise — Alerting

Prometheus evaluates alert rules. Alertmanager receives firing alerts and routes
notifications. Start with API availability and HTTP 5xx error rate, then add
latency and workload alerts. Notification delivery requires a configured
receiver.

## Alertmanager preflight

A read-only check confirmed that all kind-lab nodes are Ready, Flux
Kustomizations and HelmReleases are Ready, and Prometheus, Grafana and
Alertmanager pods are running. All four FastAPI targets reported `up=1`.

Prometheus discovered one Alertmanager endpoint. At the time of inspection,
`Watchdog` and `etcdInsufficientMembers` were firing, with additional
cluster alerts pending. The stack already includes default PrometheusRules.
Notification delivery has not been verified.

No alert rules or notification routes were changed during this check.
Next, add FastAPI-specific availability and 5xx-rate rules through Flux.

## FastAPI alert rules

`kube-prometheus-stack/prometheusrule-fastapi.yaml` defines two alerts:

- `FastAPIUnavailable` fires after no healthy FastAPI scrape target exists for 2 minutes.
- `FastAPIHighErrorRate` fires when the 5xx ratio over 5 minutes exceeds 5% continuously for 5 minutes.

The `release: monitoring` label matches the Prometheus rule selector.
Prometheus evaluates these rules and forwards firing alerts to Alertmanager.
Notification delivery has not been configured or verified.

~~~bash
cd /mnt/d/Devops
kubectl --context=kind-lab apply --dry-run=server -f infra/monitoring/kube-prometheus-stack/prometheusrule-fastapi.yaml
git add infra/monitoring/kube-prometheus-stack infra/monitoring/README.md
git commit -m "Add FastAPI availability and error-rate alerts"
git push
kubectl --context=kind-lab get prometheusrules -n monitoring
~~~

After reconciliation, inspect the rules in the Prometheus UI under Status > Rules.
