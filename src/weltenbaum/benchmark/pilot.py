"""Runs all variants on the same tasks in the same order.

Usage: python -m weltenbaum.benchmark.pilot tasks/dev results/pilot --base-url URL --model NAME \\
    --input-price 1.0 --output-price 5.0 --max-cost 10

Prices are dollars per million tokens. The API key is read from WELTENBAUM_API_KEY.
"""

import argparse
import os
import random
from pathlib import Path

from ..adapters.chat_completions import ChatCompletionsModel, ModelError
from ..harness.core import Harness
from ..harness.llm import Completion, LanguageModel, Message
from ..harness.store import KnowledgeStore
from .report import VARIANTS, format_report, read_results
from .run import run_stream
from .tasks import Task, load_tasks


class BudgetExceeded(RuntimeError):
    pass


class BudgetedModel:
    """Refuses further calls once the budget is spent. The last call can go slightly over it."""

    def __init__(self, model: LanguageModel, input_price: float, output_price: float, max_cost: float):
        self._model = model
        self._input_price = input_price
        self._output_price = output_price
        self._max_cost = max_cost
        self.cost = 0.0

    def complete(self, messages: list[Message]) -> Completion:
        if self.cost >= self._max_cost:
            raise BudgetExceeded(f"Stopped at ${self.cost:.2f}, the limit is ${self._max_cost:.2f}")
        completion = self._model.complete(messages)
        self.cost += completion.input_tokens * self._input_price / 1_000_000
        self.cost += completion.output_tokens * self._output_price / 1_000_000
        return completion


def run_variants(tasks: list[Task], model: LanguageModel, output_dir: Path, repeats: int) -> None:
    for repeat in range(repeats):
        order = random.Random(repeat).sample(tasks, len(tasks))
        for variant in VARIANTS:
            target = output_dir / variant / str(repeat)
            if variant == "no_memory":
                run_stream(order, Harness(model), target)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with KnowledgeStore(target.parent / f"knowledge-{repeat}.db") as store:
                run_stream(order, Harness(model, store, use_contexts=variant == "contexts"), target)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare all variants with a real model.")
    parser.add_argument("tasks", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--input-price", type=float, required=True)
    parser.add_argument("--output-price", type=float, required=True)
    parser.add_argument("--max-cost", type=float, required=True)
    parser.add_argument("--repeats", type=int, default=1)
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"{args.output} already exists")

    model = ChatCompletionsModel(args.base_url, args.model, os.environ.get("WELTENBAUM_API_KEY"))
    budgeted = BudgetedModel(model, args.input_price, args.output_price, args.max_cost)
    try:
        run_variants(load_tasks(args.tasks), budgeted, args.output, args.repeats)
    except (BudgetExceeded, ModelError) as error:
        raise SystemExit(f"{error}\nFinished tasks are in {args.output}") from error
    finally:
        print(f"Cost: ${budgeted.cost:.2f}")
    print(format_report(read_results(args.output)))


if __name__ == "__main__":
    main()
