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
