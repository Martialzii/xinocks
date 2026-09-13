import json
from pathlib import Path

from agent_server import build_agent_prompt, build_branch_plan_payload, build_health_payload


def evaluate_workspace():
    results = []

    health = build_health_payload()
    results.append({
        "name": "health_payload",
        "passed": health.get("status") == "ok" and health.get("service") == "xinocks-agent",
        "details": health,
    })

    branch_plan = build_branch_plan_payload()
    results.append({
        "name": "branch_plan_payload",
        "passed": branch_plan.get("concept") == "market-and-future-plan-variations" and "user_mode" in branch_plan,
        "details": branch_plan,
    })

    prompt = build_agent_prompt()
    results.append({
        "name": "agent_prompt",
        "passed": all(token in prompt.lower() for token in ["market pressure", "guided", "reasoning", "task management"]),
        "details": prompt,
    })

    return results


def write_evaluation_report(path="evaluation_report.json"):
    results = evaluate_workspace()
    report = {
        "summary": {
            "total": len(results),
            "passed": sum(1 for item in results if item["passed"]),
            "failed": sum(1 for item in results if not item["passed"]),
        },
        "results": results,
    }
    Path(path).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    report = write_evaluation_report()
    print(json.dumps(report, indent=2))
