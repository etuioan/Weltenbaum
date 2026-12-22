"""Compares the variants of a finished run.

Usage: python -m weltenbaum.benchmark.report results/pilot
"""

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

from .run import TaskResult

VARIANTS = ("no_memory", "text_search", "contexts")
RETURN_WINDOW = 5
RESAMPLES = 10_000

# One list per repeat, in the order in which the tasks ran.
Repeats = list[list[TaskResult]]


def read_results(root: Path) -> dict[str, Repeats]:
    results = {}
    for variant in VARIANTS:
        files = sorted(root.glob(f"{variant}/*/results.jsonl"), key=lambda path: int(path.parent.name))
        results[variant] = [
            [TaskResult(**json.loads(line)) for line in file.read_text().splitlines()] for file in files
        ]
    orders = [[[result.task_id for result in repeat] for repeat in repeats] for repeats in results.values()]
    if not orders[0] or any(order != orders[0] for order in orders):
        raise ValueError("The variants did not finish the same tasks, they can't be compared")
    return results


def solve_rate(repeats: Repeats) -> float:
    return mean(result.solved for repeat in repeats for result in repeat)


def return_rate(repeats: Repeats) -> float | None:
    """Solve rate of the first tasks after a known context comes back."""
    solved = []
    for repeat in repeats:
        seen: set[str] = set()
        previous, position = None, RETURN_WINDOW
        for result in repeat:
            if result.context != previous:
                position = 0 if result.context in seen else RETURN_WINDOW
            if position < RETURN_WINDOW:
                solved.append(result.solved)
            position += 1
            previous = result.context
            seen.add(result.context)
    return mean(solved) if solved else None


def harm(repeats: Repeats, baseline: Repeats) -> float:
    """Share of tasks that the baseline solves and the variant doesn't."""
    pairs = [
        (result.solved, before.solved)
        for repeat, reference in zip(repeats, baseline, strict=True)
        for result, before in zip(repeat, reference, strict=True)
    ]
    return mean(before and not solved for solved, before in pairs)


def recognition_rate(repeats: Repeats) -> float:
    """A context is recognised if it gets the number it got the first time, and no other context has it."""
    right = []
    for repeat in repeats:
        number_of: dict[str, int] = {}
        for result in repeat:
            number = result.recognized_context
            if result.context in number_of:
                right.append(number == number_of[result.context])
            else:
                is_new = number is not None and number not in number_of.values()
                right.append(is_new)
                if is_new:
                    number_of[result.context] = number
    return mean(right)


def tokens_per_solved_task(repeats: Repeats) -> float | None:
    results = [result for repeat in repeats for result in repeat]
    tokens = sum(
        r.input_tokens + r.output_tokens + r.memory_input_tokens + r.memory_output_tokens for r in results
    )
    solved = sum(result.solved for result in results)
    return tokens / solved if solved else None


def difference(better: Repeats, worse: Repeats) -> tuple[float, float, float]:
    """Difference of the solve rates with a 95 % interval, bootstrapped over tasks."""
    by_task: dict[str, list[int]] = defaultdict(list)
    for sign, repeats in ((1, better), (-1, worse)):
        for repeat in repeats:
            for result in repeat:
                by_task[result.task_id].append(sign * result.solved)
    gains = [2 * mean(values) for values in by_task.values()]
    rng = random.Random(0)
    samples = sorted(mean(rng.choices(gains, k=len(gains))) for _ in range(RESAMPLES))
    return mean(gains), samples[int(0.025 * RESAMPLES)], samples[int(0.975 * RESAMPLES)]


def format_report(results: dict[str, Repeats]) -> str:
    lines = [f"{'':<14}{'solved':>8}{'return':>8}{'harm':>8}{'tokens per solved task':>25}"]
    for variant, repeats in results.items():
        returned, tokens = return_rate(repeats), tokens_per_solved_task(repeats)
        lines.append(
            f"{variant:<14}{solve_rate(repeats):>8.0%}"
            f"{'-' if returned is None else f'{returned:.0%}':>8}"
            f"{harm(repeats, results['no_memory']):>8.0%}"
            f"{'-' if tokens is None else f'{tokens:,.0f}':>25}"
        )
    lines.append(f"\ncontexts recognised: {recognition_rate(results['contexts']):.0%}")
    for better, worse in (("text_search", "no_memory"), ("contexts", "text_search")):
        gain, low, high = (100 * value for value in difference(results[better], results[worse]))
        lines.append(f"{better} minus {worse}: {gain:+.0f} points, 95 % interval {low:+.0f} to {high:+.0f}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare the variants of a finished run.")
    parser.add_argument("results", type=Path)
    print(format_report(read_results(parser.parse_args().results)))


if __name__ == "__main__":
    main()
