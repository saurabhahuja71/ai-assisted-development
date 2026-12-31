---
paths:
  - "tests/**"
---
# Test rules
- One behaviour per test, named `test_<unit>_<behaviour>`.
- Take expected values from `policies/` or `specs/`, never from running the code under test.
- Cover the boundary, one step below it and one step above it.
- No network, no real model: use `ap_agent.testing.ScriptedLLM`.
