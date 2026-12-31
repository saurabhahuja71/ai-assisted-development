"""wayflow_flow — the same exception workflow as an Oracle WayFlow Flow."""
from wayflowcore.controlconnection import ControlFlowEdge
from wayflowcore.dataconnection import DataFlowEdge
from wayflowcore.flow import Flow
from wayflowcore.property import StringProperty
from wayflowcore.steps import BranchingStep, CompleteStep, InputMessageStep, OutputMessageStep, StartStep, ToolExecutionStep
from wayflowcore.tools import ServerTool

from .tools import NotFound
from .triage import NEEDS_APPROVAL, triage_invoice


def _route(invoice_number: str) -> dict[str, str]:
    try:
        result = triage_invoice(invoice_number)
    except NotFound as exc:
        return {"branch": "not_found", "route": "none", "reason": str(exc)}
    branch = "approval" if result.route in NEEDS_APPROVAL else "auto"
    return {"branch": branch, "route": result.route, "reason": f"{result.reason} ({result.policy_ref})"}


def _answer(reply: str) -> str:
    return "yes" if reply.strip().lower() in {"yes", "y", "approve"} else "no"


ROUTE_TOOL = ServerTool(
    name="route_invoice", description="Route one invoice with the policy rules", func=_route,
    input_descriptors=[StringProperty("invoice_number")],
    output_descriptors=[StringProperty("branch"), StringProperty("route"), StringProperty("reason")])
ANSWER_TOOL = ServerTool(
    name="read_answer", description="Turn the reviewer's reply into yes or no; anything unclear is no", func=_answer,
    input_descriptors=[StringProperty("reply")], output_descriptors=[StringProperty("decision")])


def build_flow() -> Flow:
    start = StartStep(name="start", input_descriptors=[StringProperty("invoice_number")])
    route = ToolExecutionStep(name="route", tool=ROUTE_TOOL)
    branch = BranchingStep(name="branch", branch_name_mapping={"approval": "approval", "auto": "auto", "not_found": "not_found"})
    ask = InputMessageStep(name="ask", message_template="Approve '{{route}}' for {{invoice_number}}? {{reason}} (yes/no)")
    read = ToolExecutionStep(name="read", tool=ANSWER_TOOL)
    check = BranchingStep(name="check", branch_name_mapping={"yes": "yes"})
    done = OutputMessageStep(name="done", message_template="DONE {{invoice_number}}: {{route}}")
    declined = OutputMessageStep(name="declined", message_template="DECLINED {{invoice_number}}: {{route}}")
    missing = OutputMessageStep(name="missing", message_template="NOT_FOUND {{invoice_number}}")
    end = CompleteStep(name="end")

    control = [
        ControlFlowEdge(start, route), ControlFlowEdge(route, branch),
        ControlFlowEdge(branch, ask, source_branch="approval"), ControlFlowEdge(branch, done, source_branch="auto"),
        ControlFlowEdge(branch, missing, source_branch="not_found"),
        ControlFlowEdge(branch, missing, source_branch=BranchingStep.BRANCH_DEFAULT),
        ControlFlowEdge(ask, read), ControlFlowEdge(read, check),
        ControlFlowEdge(check, done, source_branch="yes"),
        ControlFlowEdge(check, declined, source_branch=BranchingStep.BRANCH_DEFAULT),
        ControlFlowEdge(done, end), ControlFlowEdge(declined, end), ControlFlowEdge(missing, end),
    ]
    data = [
        DataFlowEdge(start, "invoice_number", route, "invoice_number"),
        DataFlowEdge(route, "branch", branch, BranchingStep.NEXT_BRANCH_NAME),
        DataFlowEdge(ask, InputMessageStep.USER_PROVIDED_INPUT, read, "reply"),
        DataFlowEdge(read, "decision", check, BranchingStep.NEXT_BRANCH_NAME),
    ]
    for step in (ask, done, declined, missing):
        data.append(DataFlowEdge(start, "invoice_number", step, "invoice_number"))
    for step in (ask, done, declined):
        data.append(DataFlowEdge(route, "route", step, "route"))
    data.append(DataFlowEdge(route, "reason", ask, "reason"))
    return Flow(name="ap_exception_flow", begin_step=start, control_flow_edges=control, data_flow_edges=data)
