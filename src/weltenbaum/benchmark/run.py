import json
from dataclasses import asdict, dataclass
from pathlib import Path

from ..harness.llm import LanguageModel
from ..harness.loop import Attempt, Limits, solve
from ..harness.sandbox import DockerSandbox, pack
from .grading import Grade, grade
from .tasks import Task


@dataclass(frozen=True)
class TaskResult:
    task_id: str
    context: str
    uses_rule: bool
    solved: bool
    submitted: bool
    steps: int
    input_tokens: int
    output_tokens: int


def run_stream(
    tasks: list[Task], model: LanguageModel, output_dir: Path, limits: Limits = Limits()
) -> list[TaskResult]:
    """Runs the tasks in the given order and writes one line per task as soon as it is done."""
    output_dir.mkdir(parents=True, exist_ok=False)
    results = []
    for task in tasks:
        attempt, verdict = _run_task(task, model, limits)
        result = TaskResult(
            task_id=task.id,
            context=task.context,
            uses_rule=task.rule is not None,
            solved=verdict is not None and verdict.passed,
            submitted=attempt.submitted,
            steps=attempt.steps,
            input_tokens=attempt.input_tokens,
            output_tokens=attempt.output_tokens,
        )
        results.append(result)
        _append_line(output_dir / "results.jsonl", asdict(result))
        _append_line(
            output_dir / "transcripts.jsonl",
            {
                "task_id": task.id,
                "messages": [asdict(message) for message in attempt.messages],
                "feedback": verdict.feedback if verdict else None,
            },
        )
    return results


def _run_task(task: Task, model: LanguageModel, limits: Limits) -> tuple[Attempt, Grade | None]:
    with DockerSandbox() as sandbox:
        sandbox.put(pack(task.files))
        attempt = solve(task.statement, model, sandbox, limits)
        if not attempt.submitted:
            return attempt, None
        archive = sandbox.snapshot()
    return attempt, grade(archive, task.hidden_test)


def _append_line(path: Path, record: dict[str, object]) -> None:
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")
