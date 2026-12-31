"""agent — a small ReAct loop: reason, call tools, observe, answer with a validated decision."""
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .schemas import ExceptionDecision
from .tools import call_tool, openai_tools

SYSTEM = (Path(__file__).parent / "prompts" / "system.txt").read_text(encoding="utf-8")


@dataclass
class AgentRun:
    """The result of one agent run, with everything needed to review it."""

    decision: ExceptionDecision | None = None
    answer: str = ""
    trace: list[dict] = field(default_factory=list)
    stopped: str = "final"  # final | max_steps | invalid_output


def parse_decision(text: str) -> ExceptionDecision:
    """Extract and validate the JSON decision; raises ValueError when there is none."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("the answer contains no JSON object")
    try:
        return ExceptionDecision.model_validate_json(match.group(0))
    except ValidationError as exc:
        raise ValueError("; ".join(f"{e['loc']}: {e['msg']}" for e in exc.errors())) from exc


def run_agent(llm: Any, model: str, question: str, max_steps: int = 8, repairs: int = 1) -> AgentRun:
    """Run the loop until a valid decision, the step limit or an answer that cannot be repaired."""
    messages: list[dict] = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    run = AgentRun()
    for step in range(1, max_steps + 1):
        reply = llm.chat.completions.create(model=model, messages=messages, tools=openai_tools(),
                                            temperature=0, max_tokens=2000).choices[0].message
        if reply.tool_calls:
            messages.append({"role": "assistant", "content": reply.content or "", "tool_calls": [
                {"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}}
                for c in reply.tool_calls]})
            for call in reply.tool_calls:
                result = call_tool(call.function.name, call.function.arguments)
                payload = json.loads(result)
                run.trace.append({"step": step, "tool": call.function.name, "arguments": call.function.arguments,
                                  "ok": not (isinstance(payload, dict) and "error" in payload), "result": result})
                messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
            continue
        run.answer = (reply.content or "").strip()
        try:
            run.decision = parse_decision(run.answer)
            return run
        except ValueError as exc:
            if repairs == 0:
                run.stopped = "invalid_output"
                return run
            repairs -= 1
            request = f"Your answer was not valid: {exc}. Reply with only the corrected JSON object."
            messages += [{"role": "assistant", "content": run.answer}, {"role": "user", "content": request}]
    run.stopped = "max_steps"
    return run
