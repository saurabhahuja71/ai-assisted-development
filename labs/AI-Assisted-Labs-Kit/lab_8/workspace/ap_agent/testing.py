"""testing — a scripted model for fast, free and repeatable agent tests (provided).

    llm = ScriptedLLM([tool_turn("check_matching", invoice_number="INV-88003"), text_turn('{"invoice_number": ...}')])
    run = run_agent(llm, "scripted", "What should happen to INV-88003?")
    llm.requests   -> every request the agent sent (messages, tools)

It has the same interface as the OpenAI client: llm.chat.completions.create(...).choices[0].message
"""
import copy
import json
from types import SimpleNamespace

MAX_REQUESTS = 40


def tool_turn(*names, **arguments):
    """One model turn that calls a tool. tool_turn("a", x=1) or tool_turn(("a", {...}), ("b", {...}))."""
    calls = [(n, arguments) if isinstance(n, str) else n for n in names]
    return {"tool_calls": [(n, a if isinstance(a, str) else json.dumps(a)) for n, a in calls]}


def text_turn(text):
    """One model turn that answers with text."""
    return {"content": text}


class ScriptedLLM:
    """Plays back a list of turns. The last turn repeats when repeat_last=True; otherwise running out is an error."""

    def __init__(self, turns, repeat_last=False):
        self.turns, self.repeat_last, self.requests, self._n = list(turns), repeat_last, [], 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **request):
        if len(self.requests) >= MAX_REQUESTS:
            raise AssertionError(f"The agent sent {MAX_REQUESTS} requests and did not stop: the loop is not bounded")
        self.requests.append(copy.deepcopy(request))
        self._check_protocol(request["messages"])
        if self._n >= len(self.turns):
            if not self.repeat_last:
                raise AssertionError(f"The agent asked for turn {self._n + 1}, but only {len(self.turns)} were scripted")
            turn = self.turns[-1]
        else:
            turn = self.turns[self._n]
        self._n += 1
        calls = [SimpleNamespace(id=f"call_{self._n}_{i}", type="function", function=SimpleNamespace(name=n, arguments=a))
                 for i, (n, a) in enumerate(turn.get("tool_calls", []))]
        message = SimpleNamespace(role="assistant", content=turn.get("content"), tool_calls=calls or None)
        return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="tool_calls" if calls else "stop")],
                               usage=SimpleNamespace(prompt_tokens=0, completion_tokens=0, total_tokens=0))

    @staticmethod
    def _check_protocol(messages):
        """Reject what a real endpoint rejects: every tool call needs exactly one matching tool message."""
        open_ids = []
        for m in messages:
            if m["role"] == "assistant":
                if open_ids:
                    raise ValueError(f"400: tool calls without a result: {open_ids}")
                open_ids = [c["id"] for c in m.get("tool_calls") or []]
            elif m["role"] == "tool":
                if m.get("tool_call_id") not in open_ids:
                    raise ValueError(f"400: tool message with unknown tool_call_id {m.get('tool_call_id')!r}")
                open_ids.remove(m["tool_call_id"])
        if open_ids:
            raise ValueError(f"400: tool calls without a result: {open_ids}")
