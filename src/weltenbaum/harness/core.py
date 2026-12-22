from dataclasses import dataclass

from .learning import reflect
from .llm import LanguageModel
from .loop import Attempt, Limits, solve
from .sandbox import Sandbox
from .store import Episode, KnowledgeStore, Note

MAX_NOTES = 5
MAX_PROJECT_CHARS = 12_000

_SHOW_PROJECT = (
    "find . -type f -size -64k -not -path '*/.*' | sort | head -n 40"
    ' | while read -r file; do echo "== $file"; head -c 1500 "$file"; echo; done'
)


@dataclass(frozen=True)
class Run:
    statement: str
    project: str
    notes: list[Note]
    attempt: Attempt


@dataclass(frozen=True)
class LearningCost:
    input_tokens: int = 0
    output_tokens: int = 0


class Harness:
    """Solves tasks and learns from the results. Without a store it has no memory."""

    def __init__(self, model: LanguageModel, store: KnowledgeStore | None = None, limits: Limits = Limits()):
        self._model = model
        self._store = store
        self._limits = limits

    def solve(self, statement: str, sandbox: Sandbox) -> Run:
        project, notes = "", []
        if self._store:
            project = sandbox.run(_SHOW_PROJECT, timeout=30).output[:MAX_PROJECT_CHARS]
            notes = self._store.search(f"{statement}\n{project}", MAX_NOTES)
        attempt = solve(_with_notes(statement, notes), self._model, sandbox, self._limits)
        return Run(statement, project, notes, attempt)

    def learn(self, run: Run, solved: bool, feedback: str) -> LearningCost:
        if not self._store:
            return LearningCost()
        messages = run.attempt.messages
        reflection = reflect(self._model, messages, run.project, run.notes, solved, feedback)
        episode = Episode(run.statement, run.project, messages, solved, feedback)
        self._store.add(episode, reflection.effects, reflection.lessons)
        return LearningCost(reflection.completion.input_tokens, reflection.completion.output_tokens)


def _with_notes(statement: str, notes: list[Note]) -> str:
    if not notes:
        return statement
    lines = [f"{note.id}. ({note.status}) {note.condition}: {note.lesson}" for note in notes]
    return (
        f"{statement}\n\n"
        "Notes from earlier tasks, possibly from other projects. Check whether a note applies here "
        "before you follow it. A candidate has not proven useful yet.\n\n" + "\n".join(lines)
    )
