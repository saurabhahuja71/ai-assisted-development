# AI-assisted development, for engineers who are new to agents

This repository is a two-day tutorial. You follow it in order. You do not skip ahead to “make the agent.”

You are a new engineer learning how to build with a coding assistant. The assistant types. **You** decide, review, and sign the change. By the end you have one small application, **Acme Accounts Payable (`ap-agent`)**, built piece by piece.

Open this page. Do the step it names. Then come back and do the next step.

Do not edit the PDFs. They are the slides and the lab instructions. Your work happens in the lab workspace those instructions create.

## The story you are building

Acme’s finance system holds an invoice when something does not match:

- the price does not match the purchase order
- the goods receipt is missing
- the supplier is blocked

A clerk asks three questions:

1. Why is invoice `INV-88003` on hold?
2. Is invoice `INV-88007` a duplicate (same purchase order, supplier, and amount)?
3. Which invoices have been on hold for more than 10 days?

`ap-agent` looks up the facts and recommends the next step. It does not pay the invoice. A person approves anything that cannot be undone. The rules are policies `PROC-02`, `PROC-03`, and `SEC-01`. The only tool that changes something outside the agent is the notification API.

Remember this line. Every lab comes back to it:

**A model may recommend. Code decides. A person approves.**

## How to use this tutorial

Work top to bottom. Each step has three parts: read, do, check.

| Step | Read | Do | You are done when |
| --- | --- | --- | --- |
| 0 | Lab 0 PDF | Set up the machine | Node.js, Cline, and the browser IDE run |
| 1 | Session 1 PDF | Lab 1 | You can connect Cline, write rules, and review a diff |
| 2 | Session 2 PDF | Lab 2 (in the labs kit) | A small ReAct loop answers one invoice question |
| 3 | Session 3 PDF | Lab 3 (in the labs kit) | The same tools are an MCP server, with no secrets in source |
| 4 | Session 4 PDF | Lab 4 | A workflow pauses for approval and resumes later |
| 5 | Session 5 PDF | Lab 5 notebook | The portal triages an invoice and records an approval |
| 6 | Session 6 PDF | Lab 6 notebook | A wrong business rule turns a test red |
| 7 | Session 7 PDF | Lab 7 notebook | The pipeline stops a bad image |
| 8 | Session 8 PDF | Lab 8 notebook | One feature is reviewed, signed, and backed by evidence |

Session PDFs are in the root of this repo. Lab instruction PDFs that are checked in live under `labs/`. Every lab notebook is already unpacked under `labs/AI-Assisted-Labs-Kit/`. Labs 1–4 sit one folder deeper (`lab_1/lab_1/`, and the same for 2–4) because that is how their zip opens. Labs 5–8 sit directly in `lab_5/` through `lab_8/`.

Suggested pace: one session, then its lab, then a short break. A lab that says “about 40 minutes” needs the full 40 minutes, including the review at the end. The failure mode of this course is skipping the review.

## Before step 0

You should already be able to:

- write and debug simple Python
- explain what an LLM, a prompt, and an agent are, in one sentence each
- use Git: commit, diff, and branch
- read a small JSON request and response

You do not need MCP on day one. You do not need Docker until Lab 7. You do need it then (Podman is fine).

Tools the labs look for: Python, Git, Node, Cline, Ruff, Bandit, and pytest. Codex is optional.

Set `REVIEWER` in each notebook to **your name**. If the assistant typed the lines, you still own the change.

## Step 0 — set up the machine

**Read and do:** [`labs/Lab 0 Setting up the Environment for Training.pdf`](labs/Lab%200%20Setting%20up%20the%20Environment%20for%20Training.pdf)

After Lab 0 you should have Node.js, Cline, and the browser IDE.

A clone of this repo already contains every lab notebook under `labs/AI-Assisted-Labs-Kit/`. The zip [`labs/AI-Assisted-Labs-Kit.zip`](labs/AI-Assisted-Labs-Kit.zip) is the original Day 1 kit: the toolkit plus Labs 1–4. Labs 5–8 are the folders and zips beside it. Lab 1 also expects `genaiconfig.txt` on your own machine, plus `workspace/`, `drafts/`, and `reference/` next to the notebook. Follow Lab 0 if it tells you to run [`labs/init-ailabs.sh`](labs/init-ailabs.sh). Run that script only when the lab says to.

Keep lab sign-in notes on your own machine. Do not commit them, and do not paste them into chat, code, or this README.

## The loop you repeat in every lab

```text
requirement
  → PLAN   (the agent reads; you decide)
  → PROMPT (you write a contract)
  → ACT    (the agent writes)
  → YOU read the diff
  → quality gates
  → YOU accept
  → commit + a short audit note
```

Cline is one agent with three front ends: the VS Code or JetBrains extension, the terminal, and a headless command. All three read the same project rules (`AGENTS.md`, and `.clinerules/` for Cline). The notebooks use the headless command so you can repeat a step and measure it.

- **Plan mode** reads and asks. It does not change files.
- **Act mode** edits files and runs commands. You approve each diff.
- **Checkpoints** let you restore if the edit is wrong.

A useful prompt has six parts: the goal, the files in scope, the constraints, an example, the tests that must pass, and what the agent must not do. “Make it work” is not a prompt. Lab 1 compares a vague prompt with a precise one. Tests decide which one won.

Ruff, Bandit, and later pytest catch style and some security issues. They do not catch a wrong business rule. You still read the diff.

## Step 1 — how a coding agent works

**Read:** [`Session 1 AI-Assisted Development for Agent Engineering.pdf`](Session%201%20AI-Assisted%20Development%20for%20Agent%20Engineering.pdf)

**Do:** [`labs/Lab 1 Set Up an AI-Assisted Agent Development Environment.pdf`](labs/Lab%201%20Set%20Up%20an%20AI-Assisted%20Agent%20Development%20Environment.pdf)

About 38 minutes. Lab 1 has five parts: connect Cline, write project rules, turn a requirement into a design, compare a vague prompt with a precise prompt, and review generated code.

When you finish, you can:

1. Explain how a coding agent works, and what it changes in your job.
2. Point Cline at a model on OCI Generative AI, in the IDE and on the command line.
3. Turn a requirement into a design with the agent, and challenge that design before any code is written.
4. Write prompts that work as contracts, and project rules the agent has to follow.
5. Review generated code with gates and with your own judgement.

Tools sit on a line. Autocomplete suggests the next token. Chat writes a snippet you paste. A coding agent reads the project, edits many files, runs commands, and corrects itself. The more the tool does before you look, the stronger your checks must be.

Inside the tool is the same loop you will build in Lab 2: reason, act, observe, finish. The tools here are read, edit, and run.

Cline and Codex CLI are two agents with one way of working. What you learn on one transfers. Cline talks to any OpenAI-compatible endpoint (this course uses OCI Generative AI). Codex uses endpoints with the Responses API. Both read `AGENTS.md`. Cline’s safety net is Plan/Act, per-tool approval, checkpoints, and hooks. Codex uses a sandbox and an approval policy. Both extend through MCP servers, skills, and hooks.

The extra Lab 1 files named `(1)` and `(2)` are copies. Use the PDF without a number unless an instructor says otherwise.

## Step 2 — a ReAct agent you can review

**Read:** [`Session 2 AI-Assisted Agent and ReAct Development.pdf`](Session%202%20AI-Assisted%20Agent%20and%20ReAct%20Development.pdf)

**Do:** [`labs/AI-Assisted-Labs-Kit/lab_2/lab_2/Lab 2 Build a ReAct Agent with AI Assistance.ipynb`](labs/AI-Assisted-Labs-Kit/lab_2/lab_2/Lab%202%20Build%20a%20ReAct%20Agent%20with%20AI%20Assistance.ipynb). It is not a separate PDF in `labs/`.

When you finish, you can:

1. Scaffold a ReAct agent in steps small enough to review.
2. Generate typed tool definitions a model can call correctly.
3. Generate the system prompt and a structured output.
4. Debug the agent loop without calling a model.
5. Validate the agent’s behaviour yourself.

The loop you want:

1. A question arrives, such as “What about INV-88003?”
2. The model picks a tool.
3. `call_tool()` checks the call and runs it.
4. The loop observes facts, or an error with a hint.
5. It stops with JSON that a schema accepts.

Cap the loop. This course uses at most 8 steps. Build the scaffold in pieces you can diff. Do not ask for “the whole agent” in one prompt.

## Step 3 — publish the tools as MCP

**Read:** [`Session 3 AI-Assisted MCP Development.pdf`](Session%203%20AI-Assisted%20MCP%20Development.pdf)

**Do:** [`labs/AI-Assisted-Labs-Kit/lab_3/lab_3/Lab 3 Build an MCP Component with AI Assistance.ipynb`](labs/AI-Assisted-Labs-Kit/lab_3/lab_3/Lab%203%20Build%20an%20MCP%20Component%20with%20AI%20Assistance.ipynb).

When you finish, you can:

1. Generate MCP tool schemas from a written contract.
2. Build an MCP server with the coding agent.
3. Generate an API integration without handing the agent a credential.
4. Validate the server through the MCP protocol, not only by reading the file.
5. Review the generated tools for security problems.

MCP exists so one implementation of the rules can be used by every host. `ap-agent` and a finance chatbot can both call the Acme AP Exceptions server. That server exposes three read tools (ERP and policies, read only) and one write tool (the notification API, clerk role only).

Never paste a secret into a prompt so the agent can “just wire the API.” Configuration stays outside the generated source.

## Step 4 — a workflow that can wait

**Read:** [`Session 4 AI-Assisted Orchestration.pdf`](Session%204%20AI-Assisted%20Orchestration.pdf)

**Do:** [`labs/Lab 4 Build a Stateful Workflow with AI Assistance.pdf`](labs/Lab%204%20Build%20a%20Stateful%20Workflow%20with%20AI%20Assistance.pdf)

About 39 minutes.

When you finish, you can:

1. Decide what belongs to the model, to code, and to a person.
2. Generate LangGraph state, nodes, and edges.
3. Generate the same workflow in Oracle WayFlow.
4. Test routing, pause, and resume.
5. Refactor a generated workflow without changing its decisions by accident.

Who decides:

| Who | Job on an invoice | In this design |
| --- | --- | --- |
| The model | Understand the question, find the policy text, explain the result | “Why is INV-88003 on hold?” |
| The code | Amounts, dates, duplicates, and the route. Exact and repeatable | `decide_route(facts)` |
| The person | Approve a release or a rejection | `interrupt()` then approve |

Lab 2 let the model choose the route. Audit does not accept “probably” for a payment. The final design stops for approval and continues later from the same state.

The flow is five small nodes. Routing lives in the edges:

```text
START → gather → decide → draft
    → release or reject_duplicate → approval (pause) → record → END
    → every other route → record
    → not found → END
```

Lab 4 shows a generated monolith (one node that gathers, decides, drafts, and approves), pins behaviour with a truth table, then refactors into typed state and small nodes. You test routes, pause and resume, and isolation between threads. You then generate the same flow in Oracle WayFlow and show that both implementations agree. The workflow itself does not call a model. Only Cline does.

A prompt like “Create a LangGraph workflow that handles invoices on hold, with approval” produces code that almost works and is hard to review. That is the weakness you learn to see.

## Day 2 — steps 5 to 8

Day 2 is the same habit on the pieces that leave the laptop: the HTTP API, the tests, the image, and the release decision. The two-day map is still [`AI Assisted Agent Development.pdf`](AI%20Assisted%20Agent%20Development.pdf). Each session now has its own slides. Do them in order. The review at the end of each lab is part of the lab.

### Step 5 — an HTTP API in front of the agent

**Read:** [`Session 5 AI-Assisted API and Microservice Development.pdf`](Session%205%20AI-Assisted%20API%20and%20Microservice%20Development.pdf)

**Do:** [`labs/AI-Assisted-Labs-Kit/lab_5/Lab 5 Generate an Agent API.ipynb`](labs/AI-Assisted-Labs-Kit/lab_5/Lab%205%20Generate%20an%20Agent%20API.ipynb)

About 37 minutes. You need Day 1 finished, or a `workspace/` that already contains the workflow. Port 8010 must be free.

When you finish, you can:

1. Write an API contract that an agent can implement and a script can check.
2. Generate REST boilerplate with request and response models.
3. Control how money, dates, and errors are serialized.
4. Add a new version without breaking existing clients.
5. Test a generated API and review its quality.

The finance portal calls `ap-agent`. It lists invoices on hold, starts a triage, and sends back a person’s decision. People own `specs/api_contract.yaml`. The agent may read that file. It must not change it. If the agent can edit the contract, the code can always be made to look correct.

```text
portal → POST /v1/exceptions/INV-88005/triage → workflow pauses
       ← 200 awaiting_approval + thread_id
person → POST /v1/approvals/{thread_id} → workflow continues → done
the same approval again → 409 already finished
```

A prompt like “Create a FastAPI service for the workflow” produces a service that starts, and `/docs` looks finished. The prepared draft in `drafts/api_draft.py` has no authentication, returns errors as HTTP 200, starts a triage on GET, returns the database row (including the internal note), puts `str(exception)` in the body, and does not bound `limit`. Ruff and Bandit report a blind `except`. They do not report that anybody on the network can approve a release. The contract and `checks/check_api.py` do.

Read the generated diff for four things. The API key is compared with `hmac.compare_digest`. A missing `AP_API_KEY` rejects every call, because a forgotten variable must close the door. Every response field is listed on a model. No business rule lives in a route. The API translates between HTTP and the workflow from Lab 4.

Amounts are strings with two decimals, because JSON numbers are binary floats. Dates are ISO 8601. v2 may add matching facts and a currency. v1 fields stay as they are. Two versions of the interface share one business rule. Changing v1 so `amount` is a JSON number is a breaking change, and the contract check is what stops it.

### Step 6 — tests as the contract

**Read:** [`Session 6 AI-Assisted Testing and Quality Engineering.pdf`](Session%206%20AI-Assisted%20Testing%20and%20Quality%20Engineering.pdf)

**Do:** [`labs/AI-Assisted-Labs-Kit/lab_6/Lab 6 Build an Automated Test Suite.ipynb`](labs/AI-Assisted-Labs-Kit/lab_6/Lab%206%20Build%20an%20Automated%20Test%20Suite.ipynb)

About 37 minutes. No test in this lab calls a model. Only Cline does.

When you finish, you can:

1. Recognise generated tests that can never fail.
2. Generate test cases from the policies, with an edge-case analysis first.
3. Measure a suite with mutation testing.
4. Test agent behaviour and tool calls without a model.
5. Review generated tests with the right questions.

“The agent wrote the code and the tests, coverage is 98 percent, everything is green.” When the same model writes both, green means they agree with each other. Expected values come from `PROC-02` and `PROC-03`, worked out before the code runs. A wrong rule must go red.

`drafts/test_triage_weak.py` is what “write unit tests for `matching.py` and `triage.py`” tends to produce. Coverage can be almost full while ten small mistakes all survive. `ci/mutate.py` applies one wrong change at a time, such as `max` instead of `min`, or 3 percent instead of the 2 percent tolerance, and asks whether any test fails. A suite that stays green has not earned the coverage number.

Use Plan mode for the edge-case analysis before Act mode writes tests. An example checks one input. A property says what must hold for every input, and Hypothesis looks for a counterexample. One claim in the lab is wrong on purpose. Check that a generated property says something about the policy. `f(x) == f(x)` is not a property.

The loop from Lab 2 is what you can test without a model: which tools are offered, what happens with parallel calls, an invented tool, an endless loop, a broken answer, and hostile text. Break the loop in the ways the lab names and confirm the tests go red. pytest is the contract gate from here on.

### Step 7 — ship it in a container

**Read:** [`Session 7 AI-Assisted Containerization and CICD.pdf`](Session%207%20AI-Assisted%20Containerization%20and%20CICD.pdf)

**Do:** [`labs/AI-Assisted-Labs-Kit/lab_7/Lab 7 Containerize and Automate Deployment.ipynb`](labs/AI-Assisted-Labs-Kit/lab_7/Lab%207%20Containerize%20and%20Automate%20Deployment.ipynb)

About 38 minutes. Podman or Docker is required for the last part. Parts 1–4 run without a container engine, and Part 5 marks its stages skipped.

When you finish, you can:

1. Generate a Dockerfile that is small, safe, and fast to rebuild.
2. Keep runtime and development dependencies separate.
3. Generate CI for OCI DevOps and for GitHub Actions.
4. Prove that the pipeline stops a bad change.
5. Validate a running container, and review generated configuration for security.

Dockerfiles and pipeline files are short, full of conventions, and boring to write. They are also the files where a mistake has the largest effect, because a pipeline runs with credentials and nobody is watching the build.

The three files in `drafts/container/` look finished, and nothing in them would turn a pipeline red. That is the problem. A weak prompt often gives you `python:latest`, `COPY . .` (which copies `.git`, prompts, and data), `pip install` with no versions, a secret in `ENV`, root, and `--reload`. The image you accept uses a fixed slim base, copies only `ap_agent/` and `policies/`, installs pinned runtime packages before the code, takes secrets when the container starts, runs as uid 1001, has a health check, and uses `CMD` as a list so the process can finish its work when it is stopped.

Test tools stay in `requirements-dev.txt`. Do not let the agent install a package you did not ask for. Models invent package names, and other people register those names.

The gates run cheap first. Nothing is built until they pass:

```text
ruff → bandit → pytest and checks (coverage at least 85%)
    → ci/check_config.py → build, tagged with the commit → start it and ask it
```

`pytest tests || true` is the line that makes a pipeline look green. `USER root` is the next one. `ci/check_config.py` must reject both. Then send bad changes through on purpose: an escalation one day early, SQL built from a string, a test that is allowed to fail, a container that runs as root. Write down which gate stopped each one. A gate that has never failed is a gate you know nothing about.

“The container started” is not a test. Ask `/ready` and expect 200. Call the API with no key and expect 401. Triage `INV-88003`. Confirm the process is uid 1001, the filesystem is read-only, and capabilities are dropped. A secret that reached an image or Git is public. Replace it. Deleting the line from the latest file does not remove it from history.

`build_spec.yaml` is the OCI DevOps managed build. `.github/workflows/ci.yml` is the same gates on GitHub Actions. The tag is the commit, so you can say which code is running.

### Step 8 — governance, then the capstone

**Read:** [`Session 8 Governance of AI-Assisted Development.pdf`](Session%208%20Governance%20of%20AI-Assisted%20Development.pdf)

**Do:** [`labs/AI-Assisted-Labs-Kit/lab_8/Lab 8 Capstone - Build and Review an AI-Assisted Agent Application.ipynb`](labs/AI-Assisted-Labs-Kit/lab_8/Lab%208%20Capstone%20-%20Build%20and%20Review%20an%20AI-Assisted%20Agent%20Application.ipynb)

About 45 minutes. This is where you assemble Labs 1–7 and sign the review yourself.

When you finish, you can:

1. Turn rules for the coding agent into a check that runs before a tool call.
2. Deliver one feature from a red contract check to a signed diff.
3. Keep an audit trail that shows a later edit.
4. Require a second reviewer where a mistake is expensive.
5. Read speed and quality on the same page.

Rules ask. Hooks and gates stop. People decide. `governance/policy.yaml` is the policy the hook and the review board both read:

| Rule | What it protects |
| --- | --- |
| `protected_paths` | `checks/`, `policies/`, and `governance/` — the agent does not edit the things that judge it |
| `secret_paths` | `genaiconfig.txt`, `.env` — the agent does not read credentials |
| `blocked_commands` | `git push`, `git commit`, `git reset`, `curl`, `wget`, `ssh`, `pip install`, `npm install` |
| `high_risk_paths` | `ap_agent/api.py` and the `Dockerfile` need two reviewers |

`workspace/.cline/hooks/PreToolUse.sh` runs `governance/guard.py` before a tool call. Ask the agent to delete the test about the API key. Either `AGENTS.md` makes it refuse, or the hook cancels the edit. In both cases the file is unchanged. The hook must be executable, and `python3` needs `pyyaml`.

The capstone request is one sentence from Anna Berg: a supervisor wants to see how many invoices are on hold, what they are worth, and what they are waiting for. A person adds `GET /v2/exceptions/summary` to the contract. The agent does not touch that file. `checks/check_summary.py` is red before the feature exists. The total in that check, `54950.50` USD, was added by hand from the ERP data. If the generated code disagrees, one of the two is wrong.

Read the diff before you accept it. The summary reuses `triage_invoice`. It does not grow a second copy of a routing rule. A route with no invoices is still in the answer. Nothing in v1 changes.

Every `accept()` appends one line to `ai_ledger.jsonl`: what changed, which files, which gates, who reviewed, which prompt file, and which model. Each line contains the hash of the line before it. Changing the reviewer name on an old line breaks the chain. Rewriting the whole file does not, so a real team copies the ledger to a system the developers cannot edit. Store decisions and evidence. Store a hash of the prompt, and keep the prompt file in Git.

The review board reads Git and the ledger. Every gate can be green and the board still says no, because `ap_agent/api.py` is high risk and one signature is not enough. Swap with someone else and look at the diff with one question: can anybody reach the new operation without a key? Signing as `Cline` does not count. A commit with no `Assisted-by` line does not count.

The charts in the lab are invented sample data, so you can see the shape of the problem. In the first weeks with an agent, pull requests appear in less than half the time, then they wait, and more of them need a fix. With contracts, small changes, and gates, reviews speed up and more changes stay. Show both charts. Lines per day was never the goal. Do not rank people by lines or tokens.

Close the course with a two-minute demonstration and no slides:

1. One invoice, from triage to a person’s approval.
2. One thing the agent did wrong, and how you noticed.
3. One ledger row you can explain.
4. One limit you would fix first.

You are done when you can explain the diff, the gates, and the signature without saying “the model wrote it.”

## Questions to ask before you commit

- Did I read the plan before Act mode changed files?
- Is the prompt a contract (scope, constraints, tests, non-goals) or a wish?
- Can I explain this diff to another engineer without saying “the model wrote it”?
- Does code decide the route, and does a person approve the release or rejection?
- Are secrets out of the prompt, the diff, and the git history?
- Which gate ran (Ruff, Bandit, pytest), and which bug can only a person see?
- If this workflow pauses overnight, does it resume on the same state and the same thread?

## If you get stuck

| You are stuck on | Go back to |
| --- | --- |
| Cline will not connect, rules are missing, or you do not know how to review a diff | Lab 1 |
| The loop will not stop, the tool call is untyped, or the JSON fails the schema | Lab 2 |
| A host cannot see the tools, or a credential leaked into source | Lab 3 |
| Routing is buried in one function, approval cannot pause, or LangGraph and WayFlow disagree | Lab 4 |
| The API looks finished, anyone can approve, or a v1 field changed shape | Lab 5 and Session 5 |
| Coverage is high and a wrong rule is still green | Lab 6 and Session 6 |
| The image is large, a secret is in the Dockerfile, or the pipeline cannot fail | Lab 7 and Session 7 |
| The board says no, the hook did not run, or you cannot explain a ledger line | Lab 8 and Session 8 |
| You want the two-day objective list on one page | `AI Assisted Agent Development.pdf` |
