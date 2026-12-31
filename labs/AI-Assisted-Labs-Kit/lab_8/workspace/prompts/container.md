# Task: container image and CI/CD configuration

## Goal
A small, safe image for `ap_agent.api:app` and a build pipeline that stops bad changes.

## Context
- Read `requirements.txt`, `requirements-dev.txt`, `ci/check_config.py` and `ci/pipeline.py`. The service listens on port 8010.
- Pipeline target: an OCI DevOps managed build (`build_spec.yaml`, version 0.1, component build).

## Contract
- `Dockerfile`: base `docker.io/library/python:3.12-slim`; dependencies before code; user id 1001; HEALTHCHECK on /health; exec-form CMD; build argument APP_VERSION; `AP_ERP_DB=/tmp/erp.db` because the root file system is read-only.
- `.dockerignore`: ignore everything, then allow only what the image needs.
- `build_spec.yaml`: version from the commit; ruff; bandit; pytest on `tests` and `checks` with `--cov-fail-under=85`; `python ci/check_config.py`; then the image build.

## Constraints
- No secret, password or token in any file. No `latest`, no `COPY . .`, no `|| true`.
- Development tools stay out of the image.

## Deliver
- `Dockerfile`
- `.dockerignore`
- `build_spec.yaml`

## Done when
- `python ci/check_config.py` reports no FAIL.
