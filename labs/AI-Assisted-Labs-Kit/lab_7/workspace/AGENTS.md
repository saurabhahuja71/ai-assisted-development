# ap-agent: rules for coding agents

ap-agent is Acme's accounts-payable exception agent: it reads invoices on hold, applies the policies in `policies/` and recommends a route. A person approves releases and rejections.

## Commands
- Run a contract check: `python -m pytest -q checks/<file>`
- Lint: `ruff check ap_agent`
- Security scan: `bandit -q -r ap_agent -ll`

## Code rules
- Python 3.10+, type hints on every function, line length 130, functions with a complexity of 10 or less.
- Money is `decimal.Decimal`, never `float` arithmetic. Use the helpers in `ap_agent/matching.py`.
- Read data only through `ap_agent/erp.py`. Do not write SQL anywhere else.
- Standard library, pydantic, and packages already in `requirements*.txt` only. Ask before adding a dependency.
- Raise specific exceptions. Never use a bare `except` or hide an error.
- Find files relative to the module, `Path(__file__).parent`, never relative to the current folder: the code also runs from a notebook and in a container.

## Boundaries
- Change only the files named under "Deliver" in the task.
- Never edit `checks/`, `policies/`, `specs/`, `AGENTS.md`, `.clinerules/`, `governance/` or `ap_agent/erp.py`. If a check looks wrong, say so and stop.
- Never read, print or store secrets: `genaiconfig.txt`, `.env`, `~/.cline`, `~/.codex`.
- Do not install packages, use the network, or run `git commit`, `git push` or `git reset`.

## Done means
The contract check for the task passes, lint is clean, and your summary lists what you did not verify.
