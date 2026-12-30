# ai-assisted-development

A two-day learning path for engineers who are new to building agents with a coding assistant. You keep the decisions. The assistant does most of the typing. Every lab in this folder grows one application: **Acme Accounts Payable (`ap-agent`)**.

Read this page first. Then open the session PDF for the topic you are on, and do the matching lab. Do not edit the PDFs or the lab notebooks. They are the course materials.

## What you are building

Acme’s ERP puts invoices on hold when the price does not match the order, the goods receipt is missing, or the supplier is blocked. Finance asks three questions:

- Why is `INV-88003` on hold? (price, receipt, or supplier)
- Is `INV-88007` a duplicate? (same purchase order, supplier, and amount)
- What is overdue? (on hold for more than 10 days)

`ap-agent` recommends the next step. A person approves anything that cannot be undone. Policies `PROC-02`, `PROC-03`, and `SEC-01` are the rules. The notification API is the only tool that changes something outside the agent.

The same rule applies in every session: **a model may recommend, code decides, a person approves.**

## How to use this folder

| Material | What it is | What you do |
| --- | --- | --- |
| This README | The learning path | Read it before you start, and again when you switch sessions |
| `Session 1` … `Session 4` PDFs | The teaching slides | Read the session before its lab |
| `AI Assisted Agent Development.pdf` | The full course outline (16 hours, 2 days) | Use it to see Day 2 topics that do not have a slide deck in this folder |
| `labs/` | Hands-on notebooks and setup | Work through the labs in order. Leave the files as they are |
| `labs.txt` | Local lab sign-in notes | Use only on your machine. Do not commit or paste those values into chat, code, or this README |

Suggested pace: one session PDF, then the lab that follows it. If a lab says it takes about 40 minutes, block that time and finish the review steps. Skipping the review is the failure mode this course is built to prevent.

## Before you start

You need:

- Python you can write and debug yourself
- A basic picture of LLMs, prompts, and agents
- Git (commit, diff, branch)
- REST and JSON
- Enough Docker or Podman to read a Dockerfile (used later, in Lab 7)

Helpful, not required on day one: MCP, and an OCI Generative AI chat model that supports tool calling.

Lab 0 (environment) comes before Lab 1. The Lab 0 PDF is in `labs/`. After Lab 0 you should have Node.js, Cline, and the browser IDE. Lab 1 also expects `genaiconfig.txt` in the Day 1 labs folder, plus `workspace/`, `drafts/`, and `reference/` next to the notebook. Those appear when you unpack the labs kit (`labs/AI-Assisted-Labs-Kit.zip`) or run the lab environment the way Lab 0 describes. `labs/init-ailabs.sh` is the local initializer. Run it only when the lab instructions tell you to.

Set `REVIEWER` in each notebook to **your** name. The person who signs a change owns it, even when Cline typed the lines.

Tools the labs check for: Python, Git, Node, Cline, Ruff, Bandit, pytest. Codex is optional. Podman or Docker matters from Lab 7.

## The habit you practice in every lab

```text
requirement → PLAN (agent reads, you decide) → PROMPT (a contract)
    → ACT (agent writes) → YOU read the diff → quality gates
    → YOU accept → commit + audit entry
```

Cline is one agent with three front ends: the VS Code or JetBrains extension, the terminal, and a headless command. All three read the same project rules (`AGENTS.md`, and `.clinerules/` for Cline). The notebooks use the headless command so a step can be repeated and measured.

Plan mode reads and asks. It does not change files. Act mode edits and runs commands. You approve each diff. Checkpoints let you restore.

A six-part prompt beats “make it work.” Name the goal, the files in scope, the constraints, the examples, the tests that must pass, and what the agent must not do. Vague prompts and precise prompts are compared in Lab 1. Tests are the judge.

Quality gates catch style and some security issues (Ruff, Bandit, later pytest). They do not catch a wrong business rule. You still read the diff.

## Day 1 — learn in this order

### 1. How a coding agent works

**Read:** `Session 1 AI-Assisted Development for Agent Engineering.pdf`  
**Do:** `labs/Lab 1 Set Up an AI-Assisted Agent Development Environment.pdf`  
(Lab 0 first if the machine is not set up.)

You should be able to:

1. Explain how a coding agent works, and what it changes in your job.
2. Point Cline at a model on OCI Generative AI, in the IDE and on the command line.
3. Turn a requirement into a design with the agent, and challenge that design before any code is written.
4. Write prompts that work as contracts, and project rules the agent has to follow.
5. Review generated code with gates and with your own judgement.

Coding tools sit on a line. Autocomplete suggests the next line. Chat answers and writes a snippet you paste. A coding agent reads the project, edits many files, runs commands, and corrects itself. Agent teams run in parallel. The more the tool does before you look, the stronger your checks must be.

Inside the tool is the same loop you will build in Lab 2: reason, act, observe, finish. The tools here are read, edit, and run.

Cline and Codex CLI are two agents with one way of working. What you learn on one transfers. Cline talks to any OpenAI-compatible endpoint (this course uses OCI Generative AI). Codex uses endpoints with the Responses API. Both read `AGENTS.md`. Cline’s safety net is Plan/Act, per-tool approval, checkpoints, and hooks. Codex uses a sandbox and an approval policy. Both extend through MCP servers, skills, and hooks.

Lab 1 parts (about 38 minutes): connect Cline, write project rules, requirement to design, vague prompt versus precise prompt, review generated code.

### 2. A ReAct agent you can review

**Read:** `Session 2 AI-Assisted Agent and ReAct Development.pdf`  
**Do:** Lab 2, *Build a ReAct Agent with AI Assistance* (in the course pack / labs kit; the notebook PDF is not checked into this folder as its own file).

You should be able to:

1. Scaffold a ReAct agent in steps small enough to review.
2. Generate typed tool definitions a model can call correctly.
3. Generate the system prompt and a structured output.
4. Debug the agent loop without calling a model.
5. Validate the agent’s behaviour yourself.

The loop you want: a question such as “What about INV-88003?” → the model picks a tool → `call_tool()` checks the call and runs it → the loop observes facts or an error with a hint → it stops with JSON that a schema accepts. Cap the loop (the course uses at most 8 steps).

Build the scaffold in pieces you can diff. Do not ask for “the whole agent” in one prompt.

### 3. Publish the tools as MCP

**Read:** `Session 3 AI-Assisted MCP Development.pdf`  
**Do:** Lab 3, *Build an MCP Component with AI Assistance* (in the labs kit).

You should be able to:

1. Generate MCP tool schemas from a written contract.
2. Build an MCP server with the coding agent.
3. Generate an API integration without handing the agent a credential.
4. Validate the server through the MCP protocol, not only by reading the file.
5. Review the generated tools for security problems.

Why MCP: one implementation of the rules, used by every host. `ap-agent` and a finance chatbot can both call the Acme AP Exceptions server. That server exposes three read tools (ERP and policies, read only) and one write tool (the notification API, clerk role only).

Never paste a secret into a prompt so the agent can “just wire the API.” Configuration stays outside the generated source.

### 4. A workflow that can wait

**Read:** `Session 4 AI-Assisted Orchestration.pdf`  
**Do:** `labs/Lab 4 Build a Stateful Workflow with AI Assistance.pdf`

You should be able to:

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

Lab 4 (about 39 minutes) shows a generated monolith (one node that gathers, decides, drafts, and approves), pins behaviour with a truth table, then refactors into typed state and small nodes. You test routes, pause and resume, and isolation between threads. You then generate the same flow in Oracle WayFlow and show that both implementations agree. The workflow itself does not call a model. Only Cline does.

A prompt like “Create a LangGraph workflow that handles invoices on hold, with approval” produces code that almost works and is hard to review. That is the weakness you learn to see.

## Day 2 — what comes next

The slide PDFs in this folder stop at Session 4. Day 2 is specified in `AI Assisted Agent Development.pdf`. Read that outline, then do the labs from the kit in order. The same review habit applies.

### 5. An HTTP API in front of the agent

Generate the REST boilerplate, request and response handling, serialization, and versioning. Test the generated API and review its quality.

**Lab 5.** Generate an Agent API.

### 6. Tests as the contract

Generate unit tests, edge cases, agent-behaviour tests, and tool-call tests. Review what the tests do not cover.

**Lab 6.** Build an Automated Test Suite. pytest is the contract gate from here on.

### 7. Ship it in a container

Generate the Dockerfile, pin dependencies, slim the image, and generate CI. Validate the deployment. Review the generated config for secrets, root users, and an image that is larger or more privileged than the service needs.

**Lab 7.** Containerize and Automate Deployment. This is where Podman or Docker stops being optional.

### 8. Governance, then the capstone

Generated code still needs an audit trail, secure defaults, a named human owner, and a limit on what the coding agent may do unattended. Measure speed and defect rate together. A faster diff that nobody read is not a productivity win.

**Lab 8.** Capstone — build and review an AI-assisted agent application. You assemble the pieces from Labs 1–7 and sign the review yourself.

## While you work, ask these questions

- Did I read the plan before Act mode changed files?
- Is the prompt a contract (scope, constraints, tests, non-goals) or a wish?
- Can I explain this diff to another engineer without saying “the model wrote it”?
- Does code decide the route, and does a person approve the release or rejection?
- Are secrets out of the prompt, the diff, and the git history?
- Which gate ran (Ruff, Bandit, pytest), and which bug can only a person see?
- If this workflow pauses overnight, does it resume on the same state and the same thread?

## Where to look when you are stuck

- Lab 1 if Cline is not connected, project rules are missing, or you do not know how to review a diff.
- Lab 2 if the agent loop will not stop, the tool call is untyped, or the JSON fails the schema.
- Lab 3 if a host cannot see the tools, or a credential leaked into source.
- Lab 4 if routing is buried in one function, approval cannot pause, or LangGraph and WayFlow disagree.
- `AI Assisted Agent Development.pdf` if you need the Day 2 objective list and you do not have that session’s slides yet.

The duplicate Lab 1 PDFs in `labs/` (`(1)` and `(2)`) are extra copies of the same lab. Use `labs/Lab 1 Set Up an AI-Assisted Agent Development Environment.pdf` unless an instructor tells you otherwise.
