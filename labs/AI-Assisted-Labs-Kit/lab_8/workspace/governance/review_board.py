"""review_board — evidence for a release decision: reads Git, the AI ledger and governance/policy.yaml, trusts nobody's word.

    python governance/review_board.py          prints the findings; exit code 1 when a rule fails
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def commits():
    """Every commit after the first one, oldest first, with its trailers and files."""
    out = []
    for sha in _git("rev-list", "--reverse", "HEAD").split()[1:]:
        subject, _, body = _git("log", "-1", "--format=%s%n%b", sha).partition("\n")
        trailers = dict(re.findall(r"^([A-Z][A-Za-z-]+): (.+)$", body, re.MULTILINE))
        files = _git("diff-tree", "--no-commit-id", "--name-only", "-r", sha).split()
        out.append({"sha": sha[:12], "subject": subject, "trailers": trailers, "files": files})
    return out


def ledger():
    path = ROOT / "ai_ledger.jsonl"
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.exists() else []


def chain_ok(rows):
    prev = "0" * 64
    for e in rows:
        body = json.dumps({k: v for k, v in e.items() if k != "hash"}, sort_keys=True).encode()
        if e.get("prev") != prev or e.get("hash") != hashlib.sha256(body).hexdigest():
            return False
        prev = e["hash"]
    return True


def _hits(files, paths):
    return [f for f in files if any(f == p or f.startswith(p) for p in paths)]


def review():
    """Returns [{"rule", "ok", "evidence"}]."""
    policy = yaml.safe_load((ROOT / "governance" / "policy.yaml").read_text(encoding="utf-8"))
    rows, all_commits = ledger(), commits()
    assisted = [c for c in all_commits if "Assisted-by" in c["trailers"]]
    recorded = {e["commit"] for e in rows}
    findings = []

    def rule(name, problems, good):
        findings.append({"rule": name, "ok": not problems, "evidence": "; ".join(problems) or good})
    rule("The audit trail is complete and unchanged",
         ([] if chain_ok(rows) else ["the hash chain of ai_ledger.jsonl is broken"])
         + [f"{c['sha']} has no ledger entry" for c in assisted if c["sha"] not in recorded]
         + [f"entry '{e['task']}' points to an unknown commit" for e in rows if e["commit"] not in {c["sha"] for c in all_commits}],
         f"{len(rows)} entries, hash chain intact, for {len(assisted)} assisted commits")
    rule("Every change says who assisted and who reviewed",
         [f"{c['sha']} lacks {t}" for c in assisted for t in policy["trailers"] if t not in c["trailers"]],
         "all trailers present")
    rule("Every required gate passed before the commit",
         [f"{e['task']}: {g}" for e in rows for g in policy["required_gates"] if g.split()[0] in ("lint", "security")
          and any(f.endswith(".py") for f in e["files"]) and not e["gates"].get(g)]
         + [f"{e['task']}: {g}" for e in rows for g in ("scope", "syntax", "no secrets") if not e["gates"].get(g)],
         ", ".join(policy["required_gates"]))
    rule("No assisted commit touches a protected file",
         [f"{c['sha']}: {', '.join(_hits(c['files'], policy['protected_paths']))}" for c in assisted
          if _hits(c["files"], policy["protected_paths"])], "checks, policies, specs and governance are untouched")
    problems = []
    for c in assisted:
        level = "high_risk" if _hits(c["files"], policy["high_risk_paths"]) else "normal"
        names = [c["trailers"].get("Reviewed-by", "")] + [e["reviewer"] for e in rows if e["commit"] == c["sha"]]
        people = {p.strip().lower() for p in re.split(r"[;,]", ";".join(names)) if p.strip()}
        people = {p for p in people if not re.search(r"\b(cline|codex|gpt|claude|bot|ai)\b", p)}
        if len(people) < policy["min_reviewers"][level]:
            problems.append(f"{c['subject'].split(':')[0]}: {len(people)} of {policy['min_reviewers'][level]} reviewers ({level})")
    rule("Enough people reviewed each change (two for high-risk files)", problems, "every change has its reviewers")
    return findings


if __name__ == "__main__":
    result = review()
    for f in result:
        print(("ok    " if f["ok"] else "FAIL  ") + f"{f['rule']}: {f['evidence']}")
    sys.exit(0 if all(f["ok"] for f in result) else 1)
