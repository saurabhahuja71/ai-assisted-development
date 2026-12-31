"""pipeline — runs the stages of build_spec.yaml on this machine, plus a deployment check (provided).

    lint · security · tests · config · build · verify        stops at the first failure

`build` and `verify` need Podman or Docker; without an engine they are reported as skipped, never as passed.
"""
import json
import secrets
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = 8019


@dataclass
class Result:
    stage: str
    status: str  # passed | failed | skipped
    seconds: float
    detail: str = ""


def engine():
    for name in ("podman", "docker"):
        if shutil.which(name) and subprocess.run([name, "info"], capture_output=True, timeout=30, check=False).returncode == 0:
            return name
    return None


def sh(args, timeout=900, env=None):
    p = subprocess.run(args, capture_output=True, text=True, cwd=ROOT, timeout=timeout, env=env, check=False)
    return p.returncode, (p.stdout + p.stderr).strip()


def _tail(out):
    return " ".join(out.splitlines()[-1:])[:160]


def http(path, method="GET", key="", port=PORT):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method=method, headers={"X-API-Key": key} if key else {})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:                                    # noqa: S310
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, {}


def verify(eng, image):
    """Deployment validation: start the image, then check health, readiness, auth, one triage and the user."""
    key, name = secrets.token_hex(12), "ap-agent-verify"
    sh([eng, "rm", "-f", name])
    rc, out = sh([eng, "run", "-d", "--name", name, "--read-only", "--tmpfs", "/tmp", "--cap-drop", "ALL",
                  "-p", f"{PORT}:8010", "-e", f"AP_API_KEY={key}", image])
    if rc:
        return False, out[-300:], []
    try:
        for _ in range(60):
            try:
                if http("/ready")[0] == 200:
                    break
            except OSError:
                pass
            time.sleep(0.5)
        else:
            return False, "never became ready: " + sh([eng, "logs", "--tail", "5", name])[1][-300:], []
        code, body = http("/v1/exceptions/INV-88003/triage", "POST", key)
        checks = [("GET /ready is 200", http("/ready")[0] == 200),
                  ("no API key is 401", http("/v1/exceptions")[0] == 401),
                  ("INV-88003 is routed to buyer_action", code == 200 and body.get("route") == "buyer_action"),
                  ("process does not run as root", sh([eng, "exec", name, "id", "-u"])[1].strip() == "1001")]
        return all(ok for _, ok in checks), "; ".join(n for n, ok in checks if not ok) or "all checks passed", checks
    finally:
        sh([eng, "rm", "-f", name])


def run(version="1.0.0", coverage=85, stages=("lint", "security", "tests", "config", "build", "verify")):
    eng, image, py, results = engine(), f"ap-agent:{version}", sys.executable, []
    commands = {
        "lint": [py, "-m", "ruff", "check", "ap_agent", "tests"],
        "security": [py, "-m", "bandit", "-q", "-r", "ap_agent", "-ll"],
        "tests": [py, "-m", "pytest", "-q", "tests", "checks", "--cov=ap_agent", f"--cov-fail-under={coverage}"],
        "config": [py, "ci/check_config.py"],
        "build": [eng or "podman", "build", *(["--format", "docker"] if eng == "podman" else []),
                  "--build-arg", f"APP_VERSION={version}", "-t", image, "."],
    }
    for stage in stages:
        t0 = time.time()
        if stage in ("build", "verify") and not eng:
            results.append(Result(stage, "skipped", 0, "no container engine is running"))
            continue
        if stage == "verify":
            ok, detail, _ = verify(eng, image)
        else:
            rc, out = sh(commands[stage])
            ok, detail = rc == 0, _tail(out) or "clean"
        results.append(Result(stage, "passed" if ok else "failed", round(time.time() - t0, 1), detail))
        if not ok:
            break
    return results


if __name__ == "__main__":
    done = run()
    for r in done:
        print(f"{r.status:8} {r.stage:9} {r.seconds:6.1f}s  {r.detail}")
    sys.exit(any(r.status == "failed" for r in done))
