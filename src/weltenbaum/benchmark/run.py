import json
from dataclasses import asdict, dataclass
from pathlib import Path

from ..harness.core import Harness, Run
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
    notes_loaded: int
    recognized_context: int | None
    memory_input_tokens: int
    memory_output_tokens: int


def run_stream(tasks: list[Task], harness: Harness, output_dir: Path) -> list[TaskResult]:
    """Runs the tasks in the given order and writes one line per task as soon as it is done."""
    output_dir.mkdir(parents=True, exist_ok=False)
    results = []
    for task in tasks:
        run, verdict = _run_task(task, harness)
        attempt = run.attempt
        solved = verdict is not None and verdict.passed
        feedback = verdict.feedback if verdict else "The step limit was reached before you submitted."
        learning = harness.learn(run, solved, feedback)
        memory_calls = [call for call in (run.recognition, learning) if call]
        result = TaskResult(
            task_id=task.id,
            context=task.context,
            uses_rule=task.rule is not None,
            solved=solved,
            submitted=attempt.submitted,
            steps=attempt.steps,
            input_tokens=attempt.input_tokens,
            output_tokens=attempt.output_tokens,
            notes_loaded=len(run.notes),
            recognized_context=run.context_id,
            memory_input_tokens=sum(call.input_tokens for call in memory_calls),
            memory_output_tokens=sum(call.output_tokens for call in memory_calls),
        )
        results.append(result)
        _append_line(output_dir / "results.jsonl", asdict(result))
        _append_line(
            output_dir / "transcripts.jsonl",
            {
                "task_id": task.id,
                "messages": [asdict(message) for message in attempt.messages],
                "feedback": feedback,
                "recognition": run.recognition.text if run.recognition else None,
                "learning": learning.text if learning else None,
            },
        )
    return results


def _run_task(task: Task, harness: Harness) -> tuple[Run, Grade | None]:
    with DockerSandbox() as sandbox:
        sandbox.put(pack(task.files))
        run = harness.solve(task.statement, sandbox)
        if not run.attempt.submitted:
            return run, None
        archive = sandbox.snapshot()
    return run, grade(archive, task.hidden_test)


def _append_line(path: Path, record: dict[str, object]) -> None:
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")
