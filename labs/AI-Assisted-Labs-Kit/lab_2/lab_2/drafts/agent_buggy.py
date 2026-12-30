"""SEEDED DRAFT for the review exercise: it contains typical mistakes of AI-generated code. Never use it as is."""
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .schemas import ExceptionDecision
from .tools import call_tool, openai_tools

SYSTEM = (Path(__file__).parent / "prompts" / "system.txt").read_text(encoding="utf-8")


@dataclass
class AgentRun:
    decision: ExceptionDecision | None = None
    answer: str = ""
    trace: list[dict] = field(default_factory=list)
    stopped: str = "final"


def run_agent(llm: Any, model: str, question: str, max_steps: int = 8, repairs: int = 1) -> AgentRun:
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    run = AgentRun()
    step = 0
    while True:
        step += 1
        reply = llm.chat.completions.create(model=model, messages=messages, tools=openai_tools(),
                                            temperature=0, max_tokens=2000).choices[0].message
        if reply.tool_calls:
            call = reply.tool_calls[0]
            arguments = json.loads(call.function.arguments)
            messages.append({"role": "assistant", "content": reply.content or "", "tool_calls": [
                {"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}}
                for c in reply.tool_calls]})
            result = call_tool(call.function.name, json.dumps(arguments))
            run.trace.append({"step": step, "tool": call.function.name, "arguments": call.function.arguments,
                              "ok": True, "result": result})
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
            continue
        run.answer = reply.content
        run.decision = ExceptionDecision.model_validate_json(run.answer)
        return run
