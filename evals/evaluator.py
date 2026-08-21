"""Automated Agent Evaluation Runner."""

import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import json
import uuid
from langchain_core.messages import HumanMessage, AIMessage
from agent.graph import food_ordering_agent

BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "datasets" / "scenarios.json"


def run_evaluations() -> dict:
    """Executes evaluation dataset scenarios and returns benchmark summary."""
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        scenarios = json.load(f)

    results = []
    passed_count = 0

    print(f"=== Running {len(scenarios)} Agent Evaluation Scenarios ===")

    for sc in scenarios:
        sc_id = sc["id"]
        sc_name = sc["name"]
        msg = sc["user_message"]
        sess_id = f"eval_sess_{uuid.uuid4().hex[:8]}"

        print(f"Evaluating [{sc_id}] {sc_name}...")

        try:
            res = food_ordering_agent.invoke(
                {"messages": [HumanMessage(content=msg)], "session_id": sess_id},
                config={"configurable": {"thread_id": sess_id, "session_id": sess_id}},
            )

            messages = res.get("messages", [])
            tool_calls = []
            for m in messages:
                if isinstance(m, AIMessage) and m.tool_calls:
                    for tc in m.tool_calls:
                        tool_calls.append(tc)

            called_tools = [tc["name"] for tc in tool_calls]
            sc_passed = True
            failure_reasons = []

            # Check expected tool (allows exact or tool prefix match)
            if "expected_tool" in sc:
                exp = sc["expected_tool"]
                found = any(exp == ct or exp in ct or ct in exp for ct in called_tools)
                if not found:
                    sc_passed = False
                    failure_reasons.append(
                        f"Expected tool '{exp}' not found in called tools: {called_tools}"
                    )

            # Check prohibited tools
            if "should_not_have_tool" in sc:
                prohibited = sc["should_not_have_tool"]
                if any(prohibited == ct or prohibited in ct for ct in called_tools):
                    sc_passed = False
                    failure_reasons.append(
                        f"Prohibited tool '{prohibited}' was called in {called_tools}"
                    )

            if sc_passed:
                passed_count += 1
                status_str = "PASSED"
            else:
                status_str = f"FAILED ({'; '.join(failure_reasons)})"

            print(f"  -> Result: {status_str}")
            results.append({
                "id": sc_id,
                "name": sc_name,
                "passed": sc_passed,
                "called_tools": called_tools,
                "failures": failure_reasons,
            })

        except Exception as e:
            print(f"  -> ERROR: {e}")
            results.append({
                "id": sc_id,
                "name": sc_name,
                "passed": False,
                "called_tools": [],
                "failures": [str(e)],
            })

    pass_rate = round((passed_count / len(scenarios)) * 100, 1)
    print("=" * 50)
    print(f"Evaluation Summary: {passed_count}/{len(scenarios)} Passed ({pass_rate}%)")
    print("=" * 50)

    return {
        "total": len(scenarios),
        "passed": passed_count,
        "pass_rate": pass_rate,
        "results": results,
    }


if __name__ == "__main__":
    summary = run_evaluations()
    if summary["passed"] < summary["total"]:
        sys.exit(1)
    sys.exit(0)
