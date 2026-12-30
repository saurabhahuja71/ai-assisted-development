"""aikit — the course toolkit for working with a coding agent, with a person in control.

    check_tools()                      what is installed on this machine
    configure_cline()                  point Cline at OCI Generative AI (key from genaiconfig.txt; never printed)
    check_fallback()                   test the optional second provider (fallback_api_key in genaiconfig.txt)
    ws = Workspace("workspace")        a Git repository that Cline may change

    ws.plan(prompt)                    Cline in Plan mode: read and discuss, no changes expected (any change is undone)
    ws.generate(task, files)           Cline in Act mode with prompts/<task>.md; records time and tokens
    ws.diff()                          what changed, line by line
    ws.review(files, check)            the quality gates: scope, syntax, lint, security, secrets, contract
    ws.trial(draft, target, check)     run the same gates on a draft, in a throwaway copy
    ws.settle(task, files, check)      keep the AI version if every gate passes, otherwise use the reviewed reference
    ws.save(message)                   commit your own change before the agent starts
    ws.accept(task, reviewer, note)    commit with an "Assisted-by" trailer and write the audit ledger

Cline runs headless with automatic approval, so it only ever works inside the Git repository of the lab, with a time limit.
Set AIKIT_MODE=reference to run a lab without Cline: every generate() step then uses the reviewed reference solution.
"""
import ast
import functools
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from labui import Raw, badge, card, note, table

PROVIDER = "openai-compatible"
TIMEOUT = int(os.environ.get("AIKIT_TIMEOUT", "420"))
THROTTLED = re.compile(r"throttl|request limit|rate.?limit|\b429\b", re.I)
BUSY = re.compile(THROTTLED.pattern + r"|overloaded|unavailable|no endpoints|not found|\b(?:402|404|50[0234])\b|ECONN|fetch failed", re.I)
FALLBACK_URL, FALLBACK_MODELS = "https://openrouter.ai/api/v1", ["z-ai/glm-5.3:free", "recursive/flint-v1.1:free"]
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY|ocid1\.(?:tenancy|user)\.oc1\.\.[a-z0-9]{20,}"
                    r"|(?i:\b\w*(?:password|secret|token|api_?key|_key)\w*)\s*[=:]\s*[\"'][^\"'\s{}<>$]{8,}[\"'])")
# On your own computer the course keeps its Cline settings apart, so your personal Cline (keys, MCP servers) is neither used nor changed.
if sys.platform != "linux":
    os.environ.setdefault("CLINE_DIR", str(Path.home() / ".cline-course"))
CLINE_DIR = Path(os.environ.get("CLINE_DIR") or Path.home() / ".cline")
PROTECTED = ("checks/", "policies/", "specs/", "governance/", ".clinerules/", ".cline/", "AGENTS.md", "ap_agent/erp.py")


# ── the machine ──────────────────────────────────────────────────────────────────────────
def _extend_path():
    """Add the usual tool folders to PATH: a Jupyter kernel often starts without them (npm global, Homebrew, nvm)."""
    home = Path.home()
    nvm = sorted((home / ".nvm/versions/node").glob("v*/bin"), key=lambda p: [int(x) for x in re.findall(r"\d+", p.parent.name)], reverse=True)
    known = os.environ.get("PATH", "").split(os.pathsep)
    extra = [home / ".npm-global/bin", home / ".local/bin", Path("/opt/homebrew/bin"), Path("/usr/local/bin"), *nvm[:1]]
    os.environ["PATH"] = os.pathsep.join(known + [str(p) for p in extra if p.is_dir() and str(p) not in known])


_extend_path()


def _find(name):
    """Locate a command, also in the npm global folder that a Jupyter kernel may not have on its PATH."""
    for p in (shutil.which(name), Path.home() / ".local/bin" / name, Path.home() / ".npm-global/bin" / name, Path("/usr/local/bin") / name):
        if p and Path(p).exists():
            return str(p)
    return None


@functools.lru_cache(maxsize=1)
def _cline_path():
    """The course needs Cline 3. A machine can also hold an older one, so look at the version, starting with the one setup-ide.sh installs."""
    for p in (Path.home() / ".npm-global/bin/cline", _find("cline")):
        if p and Path(p).exists():
            try:
                found = re.search(r"(\d+)\.\d+\.\d+", _run([str(p), "--version"], timeout=60)[1])
            except OSError:
                continue
            if found and int(found[1]) >= 3:
                return str(p)
    return None


def _run(args, cwd=None, timeout=600, env=None):
    env = {k: v for k, v in (env or os.environ).items() if k not in ("FORCE_COLOR", "CLICOLOR_FORCE")}     # Jupyter forces colour codes
    env["NO_COLOR"] = "1"
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env, stdin=subprocess.DEVNULL, check=False)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else exc.stdout or ""
        return 124, out, f"stopped after {timeout} s"


def check_tools():
    """Table of the tools used in this course. Returns True when the required ones are present."""
    need = [("python", [sys.executable, "--version"], "all labs", True), ("git", ["git", "--version"], "all labs", True),
            ("node", [_find("node") or "node", "--version"], "runs Cline", True),
            ("cline", [_cline_path() or "cline-3-not-installed", "--version"], "the coding agent", True),
            ("codex", [_find("codex") or "codex", "--version"], "optional second agent", False),
            ("ruff", [sys.executable, "-m", "ruff", "--version"], "lint gate", True),
            ("bandit", [sys.executable, "-m", "bandit", "--version"], "security gate", True),
            ("pytest", [sys.executable, "-m", "pytest", "--version"], "contract gate, Lab 6", True),
            ("podman or docker", [_find("podman") or _find("docker") or "podman", "--version"], "Lab 7", False)]
    rows, ok = [], True
    for name, cmd, used, required in need:
        try:
            rc, out, err = _run(cmd, timeout=60)
        except OSError:
            rc, out, err = 127, "", ""
        found = rc == 0
        ok = ok and (found or not required)
        version = next((x.strip() for x in (out + err).splitlines() if re.search(r"\d+\.\d+", x)), "")[:50] if found else "not found"
        rows.append({"tool": name, "version": version, "used for": used, "status": badge(found, "ready", "missing" if required else "optional")})
    table(rows, title="Tools on this machine", icon="🧰")
    if not _cline_path():
        note("Cline 3 was not found" + (f" ({_find('cline')} is an older version)" if _find("cline") else "") + ". Run: bash setup-ide.sh", "warn")
    if os.environ.get("AIKIT_MODE") == "reference":
        note("AIKIT_MODE=reference: labs run without Cline and use the reviewed reference solutions.", "warn")
    return ok


def mode():
    """'cline' when Cline can be used, otherwise 'reference'."""
    return "reference" if os.environ.get("AIKIT_MODE") == "reference" or not _cline_path() else "cline"


def _fallback():
    """The optional second provider: (base URL, key, models), or None when genaiconfig.txt has no fallback_api_key."""
    try:
        from GenAIProperties import config_path
        c = json.loads(Path(config_path()).read_text(encoding="utf-8"))
    except (ImportError, OSError, ValueError):
        return None
    key, models = str(c.get("fallback_api_key") or "").strip(), c.get("fallback_models") or FALLBACK_MODELS
    if not key or "<" in key or "PASTE" in key.upper():
        return None
    return str(c.get("fallback_base_url") or FALLBACK_URL).rstrip("/"), key, [models] if isinstance(models, str) else list(models)


@functools.lru_cache(maxsize=1)
def _fallback_dir(url, key, model):
    """Cline settings for the second provider, in a folder of their own: the OCI settings stay as they are."""
    folder = CLINE_DIR.with_name(CLINE_DIR.name + "-fallback")
    rc, out, err = _run([_cline_path(), "auth", "-p", PROVIDER, "-k", key, "-b", url, "-m", model], timeout=90, env={**os.environ, "CLINE_DIR": str(folder)})
    settings = folder / "data/settings/providers.json"
    if settings.exists():
        settings.chmod(0o600)
    if rc:
        note("The fallback provider could not be configured: " + (err or out).replace(key, "***")[-200:], "warn")
    return None if rc else folder


def check_fallback():
    """Send one short request with a tool to each fallback model. Returns True when at least one of them can be used."""
    fb = _fallback()
    if not fb:
        note("No fallback provider: fallback_api_key in genaiconfig.txt is empty. The labs work without it.", "info")
        return False
    from openai import OpenAI
    url, key, models = fb
    client, rows, usable = OpenAI(base_url=url, api_key=key, max_retries=0, timeout=60), [], False
    tool = {"type": "function", "function": {"name": "ping", "description": "Answer the request", "parameters": {"type": "object", "properties": {}}}}
    for m in models:
        try:
            msg = client.chat.completions.create(model=m, messages=[{"role": "user", "content": "Call the tool ping."}], tools=[tool], max_tokens=300).choices[0].message
            ok, detail = bool(msg.tool_calls), "answers and calls tools" if msg.tool_calls else "answers, but did not call the tool"
        except Exception as exc:  # noqa: BLE001 - every problem belongs in the table
            ok, detail = False, f"{type(exc).__name__}: {str(exc).replace(key, '***')[:160]}"
        usable = usable or ok
        rows.append({"model": m, "ok": badge(ok, "usable", "not usable now"), "detail": detail})
    table(rows, title=f"Fallback provider {url}", icon="🛟")
    return usable


def configure_cline(model=None):
    """Register the OCI Generative AI endpoint as Cline's provider. Returns True on success."""
    if mode() == "reference":
        note("Cline is not available here; the labs will use the reference solutions.", "warn")
        return False
    from GenAIProperties import GenAIProperties
    p = GenAIProperties()
    rc, out, err = _run([_cline_path(), "auth", "-p", PROVIDER, "-k", p.getAPIKey(), "-b", p.getBaseURL(),
                         "-m", model or p.getModelName()], timeout=90)
    if rc == 0:
        settings = CLINE_DIR / "data/settings/providers.json"
        if settings.exists():
            settings.chmod(0o600)                          # Cline keeps the key in plain text: owner-only access
        card("Cline is connected to OCI Generative AI", {"provider": PROVIDER, "base URL": p.getBaseURL(),
             "model": model or p.getModelName(), "API key": f"stored by Cline in {CLINE_DIR} (plain text, owner-only)"}, kind="success", icon="🔌")
    else:
        card("Cline could not be configured", (err or out).replace(p.getAPIKey(), "***")[-600:], kind="error")
    return rc == 0


# ── the repository Cline works in ────────────────────────────────────────────────────────
class Workspace:
    def __init__(self, path="workspace", reference="reference"):
        self.root, self.reference = Path(path).resolve(), Path(reference).resolve()
        self.last, self.gates, self.source = {}, {}, "ai"
        self.ledger = self.root / "ai_ledger.jsonl"
        self._lock_reference(False)                        # in case an earlier run was interrupted
        if not (self.root / ".git").exists():
            self._git("init", "-q", "-b", "main")
            self._git("config", "user.name", os.environ.get("USER") or "student")
            self._git("config", "user.email", "student@lab.example")
            self._git("add", "-A")
            self._git("commit", "-q", "-m", "Start of the lab")
        elif self._changed():
            note(f"The workspace has uncommitted changes: {', '.join(self._changed())}. Use ws.discard() to drop them.", "warn")

    # -- Git helpers
    def _git(self, *args):
        rc, out, err = _run(["git", *args], cwd=self.root)
        if rc:
            raise RuntimeError(f"git {args[0]} failed: {(err or out).strip()[:300]}")
        return out

    def _changed(self):
        out = self._git("status", "--porcelain", "--untracked-files=all")
        return sorted(line[3:].split(" -> ")[-1].strip('"') for line in out.splitlines())

    def discard(self):
        """Throw away every uncommitted change (ignored files such as erp.db stay)."""
        self._git("reset", "-q", "--hard")
        self._git("clean", "-fdq")

    def save(self, message):
        """Commit a person's own change (a decision, a prompt, a contract), so that it is never mixed with an AI change."""
        if self._changed():
            self._git("add", "-A")
            self._git("commit", "-q", "-m", message)
            note(f"Saved by a person: {message}", "info", "💾")

    def log(self, n=10):
        card("Git history", self._git("log", f"-{n}", "--format=%h  %s%n%(trailers:only,unfold,separator=%x0A)").strip(), kind="neutral", mono=True, icon="🌿")

    # -- running Cline
    def _lock_reference(self, locked):
        if self.reference.is_dir():
            self.reference.chmod(0o000 if locked else 0o755)

    def _cline(self, prompt, *flags, timeout=TIMEOUT):
        """Run Cline. When OCI limits the request rate (a busy class shares one tenancy), use the fallback provider if there is one,
        otherwise wait; either way Cline goes on from the files it has."""
        total = {"seconds": 0, "tokens": 0, "tools": []}
        fb, helpers = _fallback(), []
        steps = [(None, None, 45), (None, None, 90), (None, None, 0)]                     # (folder, model, pause before the next step)
        if fb:
            steps = [(None, None, 0), *[(fb, m, 0) for m in fb[2]], (None, None, 0)]
        for attempt, (provider, model, pause) in enumerate(steps, 1):
            folder = _fallback_dir(fb[0], fb[1], fb[2][0]) if provider else None
            if provider and not folder:
                continue
            again = "\n\n## Note\nAn earlier attempt was interrupted. Read the files it left, keep what is right and finish the task.\n" if attempt > 1 else ""
            left = max(180 if provider else 60, int(timeout - total["seconds"]))
            run = self._cline_once(prompt + again, *flags, timeout=left, folder=folder, model=model)
            total = {k: total[k] + run[k] for k in total}
            if run["tools"]:
                helpers.append(f"{model} (fallback)" if model else _model())
                self.last["model"] = " + ".join(dict.fromkeys(helpers))                  # the audit trail names every model that helped
            busy = (BUSY if provider else THROTTLED).search(run["error"])
            if run["ok"] or not busy or attempt == len(steps) or (not provider and total["seconds"] > timeout - 60 and not fb):
                break
            if fb:
                following = steps[attempt][1] or "OCI again"
                note(f"{'The fallback model' if provider else 'OCI'} is limiting requests. Cline continues with {following}.", "warn", "🛟")
            else:
                note(f"OCI is limiting the request rate for this tenancy. Cline continues in {pause} seconds (try {attempt} of 3).", "warn", "⏳")
            time.sleep(pause)
        error = re.sub(r"ocid1\.[\w.-]+", "<ocid>", run["error"])
        return {**run, **total, "seconds": round(total["seconds"], 1), "error": error.replace(fb[1], "***") if fb else error}

    def _cline_once(self, prompt, *flags, timeout=TIMEOUT, folder=None, model=None):
        if not folder and not (CLINE_DIR / "data/settings/providers.json").exists():
            configure_cline()                              # a lab opened before Lab 1 was run on this machine
        env = {**os.environ, "CLINE_TRUST_WORKSPACE": "1", "PYTHONPATH": str(self.root), "PYTHONDONTWRITEBYTECODE": "1",
               "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}"}
        if folder:
            env["CLINE_DIR"], flags = str(folder), ("-m", model, *flags)
        node = _find("node")
        if node:
            env["PATH"] += os.pathsep + str(Path(node).parent)
        t0 = time.time()
        self._lock_reference(True)                         # the agent must solve the task, not find the solution next door
        try:
            rc, out, err = _run([_cline_path(), "--json", "-P", PROVIDER, "--retries", "6", "-t", str(timeout), "-c", str(self.root), *flags, prompt],
                                cwd=self.root, timeout=timeout + 30, env=env)
        finally:
            self._lock_reference(False)
        run = {"ok": rc == 0, "seconds": round(time.time() - t0, 1), "text": "", "tokens": 0, "tools": [], "error": ""}
        finish = None
        for line in out.splitlines() + err.splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            ev = e.get("event") or {}
            if e.get("type") == "run_result":
                run["text"] = e.get("text") or run["text"]
                finish = e.get("finishReason")
            elif e.get("type") == "error":
                run["error"] = str(e.get("message") or e.get("error") or "")[:300]
            elif ev.get("type") == "usage":
                run["tokens"] = ev.get("totalInputTokens", 0) + ev.get("totalOutputTokens", 0)
            elif ev.get("type") == "content_start" and ev.get("contentType") == "tool":
                run["tools"].append(ev.get("toolName"))
        if finish and finish != "completed":              # Cline exits with 0 even when a hook or the time limit stopped it
            run["ok"], run["error"] = False, run["error"] or f"{finish}: {_stop_reason(folder or CLINE_DIR)}"
        if not run["ok"] and not run["error"]:
            run["error"] = (err.strip() or f"exit code {rc}")[-300:]
        return run

    def plan(self, prompt, fallback=None, timeout=TIMEOUT):
        """Ask Cline in Plan mode. If Cline is unavailable, show the text of the fallback file instead."""
        if mode() == "cline":
            run = self._cline(prompt, "--plan", timeout=timeout)
            if self._changed():
                note(f"Plan mode should not change files, but these changed and were restored: {', '.join(self._changed())}", "warn")
                self.discard()
            if run["ok"] and run["text"]:
                card(f"Cline · Plan mode · {run['seconds']} s · {run['tokens']:,} tokens", run["text"], kind="info", md=True, icon="🗺️")
                return run["text"]
            note(f"Cline gave no plan ({run['error'] or 'empty answer'}).", "warn")
        text = (self.reference / fallback).read_text(encoding="utf-8") if fallback else ""
        if text:
            card("Reference plan (not from Cline)", text, kind="neutral", md=True, icon="📘")
        return text

    def ask(self, prompt, timeout=TIMEOUT):
        """One free request to Cline in Act mode. Returns the run (ok, text, error, tools, seconds, tokens), or None without Cline."""
        return self._cline(prompt, timeout=timeout) if mode() == "cline" else None

    def generate(self, task, files, extra="", timeout=TIMEOUT):
        """Run prompts/<task>.md in Act mode. Files that Cline does not deliver come from the reference solution."""
        prompt = (self.root / "prompts" / f"{task}.md").read_text(encoding="utf-8") + (f"\n\n## Also\n{extra}\n" if extra else "")
        self.gates, self.source = {}, "ai"
        self.last = {"task": task, "prompt_sha": hashlib.sha256(prompt.encode()).hexdigest()[:12], "seconds": 0, "tokens": 0,
                     "attempts": self.last.get("attempts", 0) + 1 if self.last.get("task") == task else 1, "model": _model()}
        if mode() == "cline":
            run = self._cline(prompt, timeout=timeout)
            self.last.update(seconds=run["seconds"], tokens=run["tokens"])
            self._remove_extras(files)
            again = self.last["attempts"] > 1           # a second round may leave a good file as it is
            missing = [f for f in files if f not in self._changed() and not (again and (self.root / f).exists())]
            self._tidy([f for f in files if f not in missing and f.endswith(".py")])
            card(f"Cline · Act mode · {task}", {"result": badge(run["ok"] and not missing, "finished", "incomplete"), "time": f"{run['seconds']} s",
                 "tokens": f"{run['tokens']:,}", "tool calls": len(run["tools"]), "files changed": self._changed(),
                 "summary": run["text"][:700] or run["error"]}, kind="info" if not missing else "warn", icon="🤖")
        else:
            missing = files
        if missing:
            self.use_reference(missing)

    def _remove_extras(self, files):
        """Remove new files that nobody asked for, and say so. A change to an existing or protected file stays, for the scope gate to stop."""
        new = self._git("ls-files", "--others", "--exclude-standard").splitlines()
        extra = [f for f in new if f not in files and not f.startswith(PROTECTED)]
        for f in extra:
            (self.root / f).unlink()
        if extra:
            note(f"Cline also created {', '.join(extra)}, which the task did not ask for. Removed.", "warn", "✂️")

    def _tidy(self, files):
        """Let ruff repair what needs no judgement (import order, unused import, final newline), as a pre-commit hook would."""
        before = {f: (self.root / f).read_bytes() for f in files}
        if files:
            _run([sys.executable, "-m", "ruff", "check", "-q", "--fix", *files], cwd=self.root)
            if _run([sys.executable, "-m", "ruff", "check", "-q", *files], cwd=self.root)[0]:
                _run([sys.executable, "-m", "ruff", "format", "-q", *files], cwd=self.root)      # layout only, e.g. lines that are too long
        fixed = [f for f in files if (self.root / f).read_bytes() != before[f]]
        if fixed:
            note(f"ruff tidied {', '.join(fixed)} (import order, layout; no change in behaviour).", "info", "🧹")

    def use_reference(self, files):
        """Copy the reviewed reference solution of these files into the workspace, and say so."""
        known = [f for f in files if (self.reference / f).exists()]
        if not known:
            note(f"Nothing was delivered for {', '.join(files)}, and there is no reference solution. Improve the prompt and run it again.", "warn")
            return
        files = known
        for f in files:
            (self.root / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(self.reference / f, self.root / f)
        self.source = "reference"
        note(f"Using the reviewed reference solution for: {', '.join(files)}", "warn", "📘")

    # -- looking at the change
    def diff(self, path=None, lines=70):
        """The uncommitted change, coloured. Reading it is the review; the gates only support it."""
        self._git("add", "-A", "-N")
        rows = self._git("diff", "--", *([path] if path else [])).splitlines()
        self._git("reset", "-q")
        colour = {"+": "#e6ffec", "-": "#ffebe9", "@": "#ddf4ff"}
        import html
        shown = "".join(f'<div style="background:{colour.get(r[:1], "transparent")};white-space:pre;color:#1f2937">{html.escape(r) or " "}</div>'
                        for r in rows[:lines] if not r.startswith(("index ", "new file", "+++", "---")))
        more = f'<div style="color:#6b7280">… {len(rows) - lines} more lines: open the file in the editor</div>' if len(rows) > lines else ""
        card("Change to review", Raw(f'<div style="font-family:Menlo,Consolas,monospace;font-size:12px;overflow-x:auto">{shown}{more}</div>'), kind="neutral", icon="🔍")

    # -- quality gates
    def _gate_rows(self, root, files, check, changed):
        py = [f for f in files if f.endswith(".py")]
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(root)}
        rows = []

        def add(gate, ok, detail=""):
            rows.append({"gate": gate, "ok": bool(ok), "detail": detail})
        outside = [c for c in changed if c not in files]
        touched = [c for c in changed if c.startswith(PROTECTED) and c not in files]
        add("scope", not outside, ("PROTECTED FILE CHANGED: " if touched else "also changed: ") + ", ".join(touched or outside) if outside else f"only {len(files)} expected file(s)")
        absent = [f for f in files if not (root / f).exists()]
        if absent:
            add("delivered", False, "missing: " + ", ".join(absent))
            return rows
        try:
            for f in py:
                ast.parse((root / f).read_text(encoding="utf-8"))
            add("syntax", True)
        except SyntaxError as exc:
            add("syntax", False, f"line {exc.lineno}: {exc.msg}")
            return rows
        if py:
            rc, out, err = _run([sys.executable, "-m", "ruff", "check", "--output-format", "concise", *py], cwd=root, env=env)
            hits = [x for x in out.splitlines() if re.search(r":\d+:\d+: ", x)]
            add("lint (ruff)", rc == 0, "; ".join(h.split(":", 1)[1][:90] for h in hits[:4]) + (f" … {len(hits)} in total" if len(hits) > 4 else "") or err[-200:])
            rc, out, err = _run([sys.executable, "-m", "bandit", "-q", "-f", "json", "-ll", *py], cwd=root, env=env)
            try:
                found = json.loads(out[out.index("{"):])["results"]
                add("security (bandit)", not found, "; ".join(f"line {r['line_number']}: {r['issue_text'][:70]}" for r in found[:3]))
            except ValueError:
                add("security (bandit)", False, "bandit did not run: " + err[-150:])
        leaks = [f"{f}:{i}" for f in files for i, x in enumerate((root / f).read_text(encoding="utf-8").splitlines(), 1) if SECRET.search(x)]
        add("no secrets", not leaks, ", ".join(leaks))
        if check:
            rc, out, err = _run([sys.executable, "-m", "pytest", "-q", "--tb=line", *([check] if isinstance(check, str) else check)], cwd=root, env=env, timeout=240)
            last = next((x for x in reversed(out.splitlines()) if re.search(r"passed|failed|error", x)), (err or out)[-160:])
            failed = [x.split("::")[-1].split(" - ")[0] for x in out.splitlines() if x.startswith("FAILED")]
            add("contract (pytest)", rc == 0, last.strip("= ") + ("; failed: " + ", ".join(failed[:4]) + (" …" if len(failed) > 4 else "") if failed else ""))
        return rows

    def review(self, files, check=None, show=True):
        """Run every gate on the uncommitted change. Returns True when all pass."""
        rows = self._gate_rows(self.root, files, check, self._changed())
        self.gates = {r["gate"]: r["ok"] for r in rows}
        self.details = {r["gate"]: r["detail"] for r in rows if not r["ok"]}
        ok = all(self.gates.values())
        if show:
            table([{**r, "ok": badge(r["ok"])} for r in rows], title=f"Quality gates · {'all passed' if ok else 'changes needed'}", kind="success" if ok else "error", icon="🚦")
        return ok

    def trial(self, draft, target, check=None, title=None):
        """Put a draft in place of `target` in a throwaway copy, run the gates there, and return their rows."""
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "ws"
            shutil.copytree(self.root, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.db"))
            (copy / target).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(draft, copy / target)
            rows = self._gate_rows(copy, [target], check, [target])
        table([{**r, "ok": badge(r["ok"])} for r in rows], title=title or f"Gates for {Path(draft).name}", kind="data", icon="🧪")
        return rows

    def findings(self):
        """The failed gates as text: paste this into the next prompt."""
        return "\n".join(f"- {g}" for g, ok in self.gates.items() if not ok) or "none"

    def settle(self, task, files, check=None):
        """Keep the current version if every gate passes; otherwise fall back to the reference so the lab can go on."""
        if not self.review(files, check, show=False):
            failed = [g for g, ok in self.gates.items() if not ok]
            note(f"{task}: the AI version still fails {'; '.join(f'{g} [{self.details[g][:220]}]' for g in failed)}. It is replaced for the next steps.", "warn")
            self.last["ai_gates_failed"] = failed
            self.discard()
            self.use_reference(files)
            self.review(files, check)
        else:
            note(f"{task}: every gate passed ({'AI version' if self.source == 'ai' else 'reference solution'}).", "success")
        return self.source

    # -- the human decision and the audit trail
    def accept(self, task, reviewer, note_text):
        """Commit the reviewed change. A named reviewer and a note are required; a failed gate blocks the commit."""
        if not self.gates or not all(self.gates.values()):
            raise RuntimeError("Run ws.review(...) first: every gate must pass before a change is accepted.")
        if len(reviewer.strip()) < 3 or len(note_text.strip()) < 15:
            raise ValueError("Name the reviewer and say in at least 15 characters what you checked yourself.")
        files = self._changed()
        if not files:
            note("Nothing to commit: this change is already accepted.", "info")
            return
        self._git("add", "-A")
        stat = self._git("diff", "--cached", "--numstat").splitlines()
        added = sum(int(x.split()[0]) for x in stat if x[0].isdigit())
        tool = f"Cline ({self.last.get('model', '?')})" if self.source == "ai" else "reference solution"
        self._git("commit", "-q", "-m", f"{task}: {note_text}\n\nAssisted-by: {tool}\nReviewed-by: {reviewer}")
        entry = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "task": task, "commit": self._git("rev-parse", "HEAD").strip()[:12],
                 "source": self.source, "files": files, "lines_added": added, "gates": self.gates, "decision": "accepted", "reviewer": reviewer,
                 "note": note_text, **{k: v for k, v in self.last.items() if k != "task"}}
        append_ledger(self.ledger, entry)
        card(f"Accepted: {task}", {"commit": entry["commit"], "reviewer": reviewer, "source": tool, "lines added": added}, kind="success", icon="✍️")


def co_review(ws, task, reviewer, note_text):
    """A second person reviews an accepted change: adds a signed entry to the ledger."""
    first = next((e for e in reversed(read_ledger(ws.ledger)) if e["task"] == task and e["decision"] == "accepted"), None)
    if first is None:
        raise ValueError(f"No accepted change called {task!r} in the ledger")
    if len(reviewer.strip()) < 3 or len(note_text.strip()) < 15:
        raise ValueError("Name the second reviewer and say in at least 15 characters what was checked.")
    append_ledger(ws.ledger, {**{k: first[k] for k in ("task", "commit", "files", "gates", "source")},
                              "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "decision": "co-reviewed", "reviewer": reviewer, "note": note_text})
    card(f"Second review: {task}", {"commit": first["commit"], "reviewer": reviewer, "checked": note_text}, kind="success", icon="✍️")


def _stop_reason(folder=CLINE_DIR):
    """Why the last run was stopped, from Cline's own log."""
    log = folder / "data/logs/cline.log"
    try:
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()[-40:]
        return next((json.loads(x)["errorMessage"] for x in reversed(lines) if '"errorMessage"' in x), "no reason logged")
    except (OSError, ValueError):
        return "no reason logged"


def _model():
    try:
        from GenAIProperties import GenAIProperties
        return GenAIProperties().getModelName()
    except Exception:
        return "unknown"


# ── the audit ledger: one line per decision, chained by hash ─────────────────────────────
def _digest(entry):
    return hashlib.sha256(json.dumps({k: v for k, v in entry.items() if k != "hash"}, sort_keys=True).encode()).hexdigest()


def read_ledger(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()] if Path(path).exists() else []


def append_ledger(path, entry):
    rows = read_ledger(path)
    entry = {**entry, "prev": rows[-1]["hash"] if rows else "0" * 64}
    entry["hash"] = _digest(entry)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def verify_ledger(path):
    """Returns (ok, message). Any edited, removed or reordered line breaks the chain."""
    prev, rows = "0" * 64, read_ledger(path)
    for i, e in enumerate(rows, 1):
        if e.get("prev") != prev or e.get("hash") != _digest(e):
            return False, f"entry {i} ({e.get('task')}) does not match the chain"
        prev = e["hash"]
    return True, f"{len(rows)} entries, chain intact"


if __name__ == "__main__":                     # python aikit.py: is the fallback provider usable? (plain text for the terminal)
    def note(text, *_, **__):
        print(text)

    def badge(ok, yes, no):
        return yes if ok else no

    def table(rows, *_, **__):
        for r in rows:
            print(f"{r['model']}: {r['ok']} - {r['detail']}")
    sys.exit(0 if check_fallback() else 1)
