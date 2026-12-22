import tomllib
from dataclasses import dataclass
from pathlib import Path

from ..harness.sandbox import read_tree


@dataclass(frozen=True)
class Task:
    """One task of the stream.

    `context` and `rule` are for grading and analysis. The harness must never see them.
    """

    id: str
    project: str
    context: str
    rule: str | None
    statement: str
    target: str
    files: dict[str, bytes]
    hidden_test: bytes
    solutions: dict[str, str]

    def solved_with(self, solution: str) -> dict[str, bytes]:
        extended = self.files[self.target].decode() + "\n\n" + self.solutions[solution]
        return self.files | {self.target: extended.encode()}


def load_tasks(root: Path) -> list[Task]:
    tasks = [
        _load_task(task_file.parent, context_dir)
        for context_dir in sorted(root.iterdir())
        if (context_dir / "context.toml").is_file()
        for task_file in sorted(context_dir.glob("*/task.toml"))
    ]
    if not tasks:
        raise ValueError(f"No tasks found in {root}")
    return tasks


def _load_task(task_dir: Path, context_dir: Path) -> Task:
    context = tomllib.loads((context_dir / "context.toml").read_text())
    task = tomllib.loads((task_dir / "task.toml").read_text())
    return Task(
        id=f"{context_dir.name}/{task_dir.name}",
        project=context["project"],
        context=context_dir.name,
        rule=context["rule"] if task["uses_rule"] else None,
        statement=task["statement"].strip(),
        target=context["target"],
        files=read_tree(context_dir / "project") | read_tree(task_dir / "project"),
        hidden_test=(task_dir / "hidden_test.py").read_bytes(),
        solutions={path.stem: path.read_text() for path in sorted((task_dir / "solutions").glob("*.py"))},
    )
