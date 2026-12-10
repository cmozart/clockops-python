# ClockOps (Python)

A tiny web app that shows the current time **and where it was served from**: cloud, cluster, pod and version.
It is the demo workload for a multicloud CI/CD lab (GitHub Actions, GitLab CI, Argo CD, OpenShift, AWS EKS and Azure AKS).

Every deploy becomes visible in the browser: canary splits, rollbacks and failovers can be watched live.

## Features

- `/` live page: polls the API every second; the card color shows which cloud answered
- `/api/time` JSON with the time and the serving metadata
- `/healthz` and `/readyz` probes for Kubernetes
- **Chaos toggle**: `ERROR_RATE` makes `/api/time` fail on purpose, to demo automated rollback
- Non-root, multi-stage container image, compatible with OpenShift random UIDs

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `APP_TZ` | `Europe/Madrid` | Time zone shown |
| `CLOUD_PROVIDER` | `local` | `aws`, `azure`, `openshift` or `local` (sets the color) |
| `CLUSTER_NAME` | `wsl-local` | Cluster name shown |
| `APP_VERSION` | `0.1.0` | Version shown |
| `POD_NAME` | hostname | Pod name (Kubernetes Downward API) |
| `ERROR_RATE` | `0.0` | Share of failed requests, from 0.0 to 1.0 |

## Run locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --port 8000
```

## Run with Docker

```bash
docker build -t clockops:0.1.0 .
docker run --rm -p 8080:8080 --user 123456:0 clockops:0.1.0
```

`--user 123456:0` simulates the random UID that OpenShift assigns.

## Tests

```bash
pip install -r requirements-dev.txt
pytest -v
```

## Roadmap

- [x] App, non-root container and tests
- [ ] GitHub Actions: lint, tests, build, Trivy scan
- [ ] GitOps with Argo CD on a local cluster
- [ ] OpenShift
- [ ] Terraform: AWS EKS and Azure AKS
- [ ] Supply chain: cosign, Kyverno, Argo Rollouts
- [ ] Observability and DORA metrics
- [ ] AI-assisted pipeline