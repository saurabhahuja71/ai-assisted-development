# Task: the same workflow as an Oracle WayFlow Flow

## Goal
A WayFlow flow that makes exactly the same decisions as `ap_agent/workflow.py`.

## Context
- Read `ap_agent/triage.py` and `checks/check_wayflow.py`. WayFlow is the package `wayflowcore`.
- Verified imports, use these and do not guess others:
  `from wayflowcore.flow import Flow`, `from wayflowcore.controlconnection import ControlFlowEdge`, `from wayflowcore.dataconnection import DataFlowEdge`, `from wayflowcore.property import StringProperty`, `from wayflowcore.tools import ServerTool`, `from wayflowcore.steps import StartStep, ToolExecutionStep, BranchingStep, InputMessageStep, OutputMessageStep, CompleteStep`.
- `ServerTool(name, description, func, input_descriptors, output_descriptors)`. With several output descriptors, `func` returns a dict.
- `BranchingStep(name, branch_name_mapping={value: branch})` reads the input `BranchingStep.NEXT_BRANCH_NAME`; every branch and `BranchingStep.BRANCH_DEFAULT` need a `ControlFlowEdge(source, destination, source_branch=...)`.

## Contract
- `build_flow() -> Flow`, started with the input `invoice_number`.
- release and reject_duplicate ask the person with an `InputMessageStep`; anything but a clear yes declines.
- The last message is `DONE <invoice>: <route>`, `DECLINED <invoice>: <route>` or `NOT_FOUND <invoice>`.

## Constraints
- The routing rules are not repeated here: call `triage_invoice`.

## Deliver
- `ap_agent/wayflow_flow.py`

## Done when
- `python -m pytest -q checks/check_wayflow.py` passes and `ruff check ap_agent` is clean.
