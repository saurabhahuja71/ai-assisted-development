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
| 5 | Course outline, Day 2 | Lab 5 | An HTTP API sits in front of the agent |
| 6 | Course outline, Day 2 | Lab 6 | pytest is the contract |
| 7 | Course outline, Day 2 | Lab 7 | The service runs in a container |
| 8 | Course outline, Day 2 | Lab 8 | You assemble Labs 1–7 and sign the review |

Session PDFs are in the root of this repo. Lab PDFs that are checked in live under `labs/`. Labs 2, 3, and 5–8 come from the labs kit zip.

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

Lab 1 also expects `genaiconfig.txt` in the Day 1 labs folder, plus `workspace/`, `drafts/`, and `reference/` next to the notebook. Unpack [`labs/AI-Assisted-Labs-Kit.zip`](labs/AI-Assisted-Labs-Kit.zip), or follow Lab 0 if it tells you to run [`labs/init-ailabs.sh`](labs/init-ailabs.sh). Run that script only when the lab says to.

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

**Do:** Lab 2, *Build a ReAct Agent with AI Assistance*. The notebook is inside the labs kit. It is not a separate PDF in `labs/`.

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

**Do:** Lab 3, *Build an MCP Component with AI Assistance* (in the labs kit).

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

The slide PDFs in this folder stop at Session 4. Day 2 is specified in [`AI Assisted Agent Development.pdf`](AI%20Assisted%20Agent%20Development.pdf) (16 hours across two days). Read that outline, then do the labs from the kit in order. The same review habit applies.

### Step 5 — an HTTP API in front of the agent

**Lab 5.** Generate an Agent API.

Generate the REST boilerplate, request and response handling, serialization, and versioning. Test the generated API and review its quality.

### Step 6 — tests as the contract

**Lab 6.** Build an Automated Test Suite.

Generate unit tests, edge cases, agent-behaviour tests, and tool-call tests. Review what the tests do not cover. pytest is the contract gate from here on.

### Step 7 — ship it in a container

**Lab 7.** Containerize and Automate Deployment.

Generate the Dockerfile, pin dependencies, slim the image, and generate CI. Validate the deployment. Review the generated config for secrets, a process that runs as root, and an image that is larger or more privileged than the service needs. Podman or Docker is required from this lab on.

### Step 8 — governance, then the capstone

**Lab 8.** Capstone — build and review an AI-assisted agent application.

Generated code still needs an audit trail, secure defaults, a named human owner, and a limit on what the coding agent may do unattended. Measure speed and defect rate together. A faster diff that nobody read is not a productivity win.

You assemble the pieces from Labs 1–7 and sign the review yourself.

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
| You need the Day 2 objective list and you do not have that session’s slides | `AI Assisted Agent Development.pdf` |
