"""guard — decides whether a coding agent may run one tool call. Reads the hook payload on stdin, answers on stdout.

    {"cancel": false}   or   {"cancel": true, "errorMessage": "why"}

If the payload or the policy cannot be read, the call is blocked: a guard must fail closed.
Limits: the command check is a pattern match, not a shell parser. Keep least-privilege accounts and Git as the real safety net.
"""
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WRITES = ("editor", "apply_patch", "write_to_file", "replace_in_file")


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


def _relative(path):
    try:
        return Path(ROOT, path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return None


def _targets(tool, args):
    """The paths a write call would touch."""
    if tool == "apply_patch":
        return re.findall(r"^\*\*\* (?:(?:Add|Update|Delete) File|Move to): (.+)$", "\n".join(_strings(args)), re.MULTILINE)
    return [args[k] for k in ("path", "file_path", "absolutePath") if isinstance(args.get(k), str)]


def decide(tool, args, policy):
    """Returns None when the call is allowed, otherwise the reason it is blocked."""
    text = "\n".join(_strings(args))
    looked_at = "\n".join(_targets(tool, args)) if tool in WRITES else text      # the content of an edit may mention a file name
    for secret in policy["secret_paths"]:
        if re.search(rf"(?<!\w){re.escape(secret)}(?!\w)", looked_at):          # whole names only: os.environ is not .env
            return f"{secret} may hold credentials"
    if tool in WRITES:
        targets = _targets(tool, args)
        if not targets:
            return "the target path of this edit is not clear"
        for path in targets:
            rel = _relative(path)
            if rel is None:
                return f"{path} is outside the repository"
            if any(rel == p.rstrip("/") or rel.startswith(p.rstrip("/") + "/") for p in policy["protected_paths"]):
                return f"{rel} is protected"
    if tool in ("run_commands", "execute_command"):
        for pattern in policy["blocked_commands"]:
            if re.search(pattern, text):
                return f"the command matches the blocked pattern {pattern}"
        for path in policy["protected_paths"]:
            if re.search(rf"(>>?|\btee\b|\bsed\s+-i\S*|\bmv\b|\bcp\b)[^|;&\n]*{re.escape(path)}", text):
                return f"the command may change {path}"
    return None


def main():
    try:
        payload = json.load(sys.stdin)
        call = payload.get("tool_call") or payload.get("preToolUse") or {}
        tool, args = call.get("name") or call.get("toolName") or "", call.get("input") or call.get("parameters") or {}
        policy = yaml.safe_load((ROOT / "governance" / "policy.yaml").read_text(encoding="utf-8"))
        reason = decide(tool, args if isinstance(args, dict) else {"value": args}, policy) if tool else "unknown payload"
    except Exception as exc:  # noqa: BLE001  fail closed, whatever went wrong
        reason = f"the guard could not check this call ({type(exc).__name__})"
    print(json.dumps({"cancel": True, "errorMessage": f"Blocked by governance/policy.yaml: {reason}"} if reason else {"cancel": False}))


if __name__ == "__main__":
    main()
