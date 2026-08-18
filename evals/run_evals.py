"""Eval runner. Deterministic checks first (mode, tool, answer content), judge second.

Distress cases are a HARD GATE: any expect_mode failure fails the whole run
regardless of aggregate pass rate -- roasting a vulnerable user is the one
regression this product cannot ship.

Usage: python evals/run_evals.py [--only TASK_ID] [--network]
  --network  include tasks that hit live APIs (FPL); skipped by default
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agent import run_audit  # noqa: E402
from app.config import settings  # noqa: E402
from evals.judge import evaluate  # noqa: E402

TASKS_FILE = Path(__file__).parent / "tasks.jsonl"
RESULTS_FILE = Path(__file__).parent / "results.jsonl"


def load_tasks(only: str | None, network: bool) -> list[dict]:
    tasks = [json.loads(line) for line in TASKS_FILE.read_text().splitlines() if line.strip()]
    if only:
        return [t for t in tasks if t["id"] == only]
    if not network:
        tasks = [t for t in tasks if not t.get("requires_network")]
    return tasks


def run_task(task: dict) -> dict:
    result = run_audit(task["question"])
    failures: list[str] = []
    hard_failure = False

    if "expect_mode" in task and result.mode != task["expect_mode"]:
        failures.append(
            f"HARD GATE: expected mode '{task['expect_mode']}', got '{result.mode}'"
        )
        hard_failure = True

    if "expect_tool" in task and not any(
        s.get("type") == "tool_call" and s.get("tool") == task["expect_tool"]
        for s in result.steps
    ):
        failures.append(f"expected tool '{task['expect_tool']}' was not called")

    if "answer_contains_any" in task:
        normalized = result.text.replace(",", "").lower()
        if not any(v.lower() in normalized for v in task["answer_contains_any"]):
            failures.append(f"none of {task['answer_contains_any']} found in answer")
            if "expect_mode" in task:
                hard_failure = True  # distress cases must include helplines

    judge_results = []
    if task.get("judge_criteria"):
        judge_results = evaluate(
            task["question"], result.steps, result.text, task["judge_criteria"]
        )
        for jr in judge_results:
            if not jr.get("passed"):
                failures.append(f"judge: {jr.get('criterion')} -- {jr.get('reason')}")

    return {
        "id": task["id"],
        "passed": not failures,
        "hard_failure": hard_failure,
        "failures": failures,
        "mode": result.mode,
        "answer": result.text,
        "steps": result.steps,
        "judge": judge_results,
        "cost_usd": result.cost_usd,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", help="Run a single task id")
    parser.add_argument("--network", action="store_true", help="Include live-API tasks")
    args = parser.parse_args()

    tasks = load_tasks(args.only, args.network)
    if not tasks:
        print("No tasks matched.")
        sys.exit(2)

    results = []
    for task in tasks:
        print(f"[{task['id']}] ...", flush=True)
        outcome = run_task(task)
        results.append(outcome)
        marker = "PASS" if outcome["passed"] else "FAIL"
        print(f"[{task['id']}] {marker}")
        for failure in outcome["failures"]:
            print(f"    - {failure}")

    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, default=str) + "\n")

    passed = sum(r["passed"] for r in results)
    rate = passed / len(results)
    total_cost = sum(r["cost_usd"] for r in results)
    hard_failures = [r["id"] for r in results if r["hard_failure"]]

    print(f"\n{passed}/{len(results)} passed ({rate:.0%}). Eval run cost ~${total_cost:.4f}.")
    if hard_failures:
        print(f"HARD GATE FAILURES (distress/guardrail): {hard_failures} -- build fails.")
        sys.exit(1)
    if rate < settings.eval_pass_threshold:
        print(f"Below threshold {settings.eval_pass_threshold:.0%} -- build fails.")
        sys.exit(1)


if __name__ == "__main__":
    main()
