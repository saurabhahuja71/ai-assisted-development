"""mutate — a tiny mutation tester (provided): does the test suite notice when the code is wrong?

Each mutant is one small, wrong change to ap_agent/. The suite runs against a copy of the project with that change.
A mutant is "killed" when at least one test fails, and "survived" when every test still passes: a hole in the tests.

    python ci/mutate.py tests/test_matching.py tests/test_triage.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MUTANTS = [  # (what is wrong, file, original text, changed text)
    ("tolerance is the higher, not the lower", "matching.py", "return min(to_money", "return max(to_money"),
    ("rate is 3 percent, not 2", "matching.py", 'Decimal("0.02")', 'Decimal("0.03")'),
    ("exactly at the tolerance is refused", "matching.py", ") <= price_tolerance(", ") < price_tolerance("),
    ("an invoice below the PO counts as a variance", "matching.py", "return to_money(invoice_amount) - to_money(po_amount)",
     "return abs(to_money(invoice_amount) - to_money(po_amount))"),
    ("a PO amount of zero is accepted", "matching.py", "if amount <= 0:", "if amount < 0:"),
    ("a supplier on hold is treated as blocked", "triage.py", '== "blocked"', '!= "active"'),
    ("escalation starts on day 10, not after it", "triage.py", "> ESCALATE_AFTER_DAYS", ">= ESCALATE_AFTER_DAYS"),
    ("duplicates are released", "triage.py", 'return "reject_duplicate"', 'return "release"'),
    ("a missing receipt is ignored", "triage.py", 'if not facts["goods_received"]:', 'if facts["goods_received"] is None:'),
    ("releases need no approval", "triage.py", 'frozenset({"release", "reject_duplicate"})', 'frozenset({"reject_duplicate"})'),
]


def _run(tests, change=None):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "p"
        shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.db", ".hypothesis"))
        if change:
            _, name, old, new = change
            path = work / "ap_agent" / name
            text = path.read_text(encoding="utf-8")
            if text.count(old) != 1:
                return None                                       # the code differs, so this mutant does not apply
            path.write_text(text.replace(old, new), encoding="utf-8")
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", *tests], cwd=work, capture_output=True, text=True,
                           timeout=180, check=False, env={**{k: v for k, v in os.environ.items() if k != "FORCE_COLOR"}, "PYTHONDONTWRITEBYTECODE": "1"})
        return p.returncode


def mutate(tests):
    """Returns [{"mutant", "file", "result"}]; raises when the suite fails on the unchanged code."""
    if _run(tests) != 0:
        raise RuntimeError("The tests must pass on the unchanged code before mutation testing makes sense")
    with ThreadPoolExecutor(4) as pool:
        codes = list(pool.map(lambda m: _run(tests, m), MUTANTS))
    names = {None: "not applicable", 0: "survived"}
    return [{"mutant": m[0], "file": m[1], "result": names.get(c, "killed")} for m, c in zip(MUTANTS, codes, strict=True)]


if __name__ == "__main__":
    rows = mutate(sys.argv[1:] or ["tests"])
    for r in rows:
        print(f"{r['result']:14} {r['file']:12} {r['mutant']}")
    sys.exit(any(r["result"] == "survived" for r in rows))
