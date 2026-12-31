"""check_config — a small linter for container and pipeline files (provided). Exit code 1 when a rule fails.

    python ci/check_config.py                 checks Dockerfile, .dockerignore, requirements.txt, build_spec.yaml, GitHub workflow
    python ci/check_config.py path/to/dir     checks the same files in another folder

It covers the mistakes coding agents make most often. Use hadolint and Trivy as well in production.
"""
import re
import sys
from pathlib import Path

import yaml

SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{8,}|(?i:password|secret|api[_-]?key|token)\s*[=:]\s*['\"]?[A-Za-z0-9_\-^@]{8,})")


def _instructions(text):
    joined = re.sub(r"\\\s*\n", " ", "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#")))
    return [(m.group(1).upper(), m.group(2).strip()) for m in re.finditer(r"^\s*([A-Za-z]+)\s+(.*)$", joined, re.MULTILINE)]


def check_dockerfile(path):
    text = path.read_text()
    ins = _instructions(text)
    get = lambda name: [arg for op, arg in ins if op == name]  # noqa: E731
    first = lambda pred: next((i for i, x in enumerate(ins) if pred(x)), 10**6)  # noqa: E731
    base = get("FROM")[-1] if get("FROM") else ""
    req, install = first(lambda x: x[0] == "COPY" and "requirements" in x[1]), first(lambda x: "pip install" in x[1])
    code = first(lambda x: x[0] in ("COPY", "ADD") and (x[1].startswith(". ") or "ap_agent" in x[1]))
    user = get("USER")[-1].split(":")[0] if get("USER") else "root"
    return [
        ("pinned, slim base image", bool(re.search(r":\d", base)) and "latest" not in base and "slim" in base, base),
        ("dependencies are copied and installed before the code", req < install < code, "keeps the pip layer cached"),
        ("no COPY . (copies secrets, notebooks, .git)", not any(a.split()[0] == "." for a in get("COPY") + get("ADD")), ""),
        ("no secrets in ENV, ARG or RUN", not any(SECRET.search(a) for op, a in ins if op in ("ENV", "ARG", "RUN")), ""),
        ("runs as a non-root user", user not in ("root", "0"), f"USER {user}"),
        ("has a HEALTHCHECK", bool(get("HEALTHCHECK")), ""),
        ("exec-form CMD (receives SIGTERM)", bool(get("CMD")) and get("CMD")[-1].startswith("["), (get("CMD") or [""])[-1][:60]),
        ("no --reload or debug server", "--reload" not in text and "debug" not in text.lower(), ""),
    ]


def check_requirements(path):
    lines = [x.split("#")[0].strip() for x in path.read_text().splitlines()]
    loose = [x for x in lines if x and "==" not in x]
    dev = [x for x in lines if re.match(r"(pytest|ruff|bandit|jupyter|ipykernel|matplotlib)", x)]
    return [("runtime dependencies are pinned", not loose, ", ".join(loose)), ("no development tools in the image", not dev, ", ".join(dev))]


def check_dockerignore(path):
    lines = path.read_text().splitlines() if path.exists() else []
    ok = "*" in lines or {".env", ".git"} <= {x.strip("/") for x in lines}
    return [(".dockerignore keeps secrets and .git out", ok, "missing" if not lines else "")]


GATES = {"lint": "ruff", "security scan": "bandit", "tests": "pytest", "coverage threshold": "--cov-fail-under", "config check": "check_config"}


def check_build_spec(path):
    text, doc = path.read_text(), yaml.safe_load(path.read_text())
    steps = doc.get("steps", [])
    shape = doc.get("component") == "build" and bool(steps) and all({"type", "name", "command"} <= set(s) for s in steps)
    missing = [g for g, word in GATES.items() if word not in text]
    order = [i for i, s in enumerate(steps) if "docker build" in s.get("command", "") or "podman build" in s.get("command", "")]
    tests = [i for i, s in enumerate(steps) if "pytest" in s.get("command", "")]
    return [("build_spec.yaml: valid OCI DevOps structure", shape, f"{len(steps)} steps"),
            ("build_spec.yaml: every gate is present", not missing, "missing: " + ", ".join(missing) if missing else ""),
            ("build_spec.yaml: tests run before the image is built", bool(tests and order) and max(tests) < min(order), ""),
            ("build_spec.yaml: no gate is ignored (|| true)", "|| true" not in text and "continue-on-error" not in text, ""),
            ("build_spec.yaml: no secrets", not SECRET.search(text), "")]


def check_workflow(path):
    text, doc = path.read_text(), yaml.safe_load(path.read_text())
    missing = [g for g, word in GATES.items() if word not in text]
    return [("GitHub workflow: least-privilege permissions", doc.get("permissions") == {"contents": "read"}, str(doc.get("permissions"))),
            ("GitHub workflow: no pull_request_target", "pull_request_target" not in text, ""),
            ("GitHub workflow: every gate is present", not missing and "continue-on-error" not in text, ", ".join(missing))]


def check_all(root="."):
    root, rows = Path(root), []
    for name, fn in (("Dockerfile", check_dockerfile), ("requirements.txt", check_requirements), (".dockerignore", check_dockerignore),
                     ("build_spec.yaml", check_build_spec), (".github/workflows/ci.yml", check_workflow)):
        if (root / name).exists() or name == ".dockerignore":
            rows += [{"file": name, "rule": r.split(": ")[-1], "ok": bool(ok), "detail": d} for r, ok, d in fn(root / name)]
    return rows


if __name__ == "__main__":
    found = check_all(sys.argv[1] if len(sys.argv) > 1 else ".")
    for row in found:
        print(("ok    " if row["ok"] else "FAIL  ") + f"{row['file']}: {row['rule']}" + (f" ({row['detail']})" if row["detail"] else ""))
    sys.exit(0 if found and all(r["ok"] for r in found) else 1)
