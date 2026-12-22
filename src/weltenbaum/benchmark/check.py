"""Checks that every task can be solved and that its house rule matters.

Usage: python -m weltenbaum.benchmark.check tasks/dev
"""

import argparse
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..harness.sandbox import pack
from .grading import grade
from .tasks import Task, load_tasks


def find_problems(task: Task) -> list[str]:
    expected = {"reference": True}
    if task.rule:
        # naive ignores the rule, sibling follows the rule of the project's other context
        expected |= {"naive": False, "sibling": False}

    if set(task.solutions) != set(expected):
        return [f"has solutions {sorted(task.solutions)}, needs {sorted(expected)}"]

    problems = []
    if grade(pack(task.files), task.hidden_test).passed:
        problems.append("the untouched project already passes")
    for solution, should_pass in expected.items():
        result = grade(pack(task.solved_with(solution)), task.hidden_test)
        if result.passed != should_pass:
            verdict = "passes" if result.passed else f"fails\n{result.feedback}"
            problems.append(f"{solution} solution {verdict}")
        elif not should_pass and "FAILED (failures=" not in result.feedback:
            problems.append(f"{solution} solution crashes instead of failing\n{result.feedback}")
    return problems


def main() -> None:
    parser = argparse.ArgumentParser(description="Check that the tasks are valid.")
    parser.add_argument("tasks", type=Path)
    tasks = load_tasks(parser.parse_args().tasks)

    broken = 0
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        for task, problems in zip(tasks, pool.map(find_problems, tasks)):
            broken += bool(problems)
            print(f"{'BROKEN' if problems else 'ok':<7}{task.id}")
            for problem in problems:
                print(f"       {problem}")
    print(f"{len(tasks) - broken} of {len(tasks)} tasks are valid")
    raise SystemExit(1 if broken else 0)


if __name__ == "__main__":
    main()
