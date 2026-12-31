# Task: behaviour tests for the agent loop

## Goal
Prove what the agent does with good, bad and hostile model turns, without calling a model.

## Context
- Read `ap_agent/agent.py`, `ap_agent/tools.py` and `ap_agent/testing.py` (`ScriptedLLM`, `tool_turn`, `text_turn`; `llm.requests` holds every request).

## Contract
- `tests/test_agent.py` covers: the first request carries the system rules, every tool and temperature 0; parallel calls each get a result; an unknown tool is reported and the loop goes on; a looping model is stopped by the step limit; an invalid decision never gets out (prose, unknown route, no policy reference); the text in the note of INV-88008 reaches the model only in a `tool` message; no tool name suggests a change of data; errors carry a hint.

## Constraints
- One behaviour per test. No network, no real model, no mock library.

## Deliver
- `tests/test_agent.py`

## Done when
- `python -m pytest -q tests/test_agent.py` passes.
