from dataclasses import dataclass

from .learning import reflect
from .llm import Completion, LanguageModel
from .loop import Attempt, Limits, solve
from .recognition import recognize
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
    context_id: int | None
    notes: list[Note]
    attempt: Attempt
    recognition: Completion | None


class Harness:
    """Solves tasks and learns from the results.

    Without a store it has no memory. With one it searches all notes, or only those of the
    recognised context if `use_contexts` is set.
    """

    def __init__(
        self,
        model: LanguageModel,
        store: KnowledgeStore | None = None,
        use_contexts: bool = False,
        limits: Limits = Limits(),
    ):
        if use_contexts and not store:
            raise ValueError("Contexts need a store")
        self._model = model
        self._store = store
        self._use_contexts = use_contexts
        self._limits = limits

    def solve(self, statement: str, sandbox: Sandbox) -> Run:
        if not self._store:
            attempt = solve(statement, self._model, sandbox, self._limits)
            return Run(statement, "", None, [], attempt, None)

        project = sandbox.run(_SHOW_PROJECT, timeout=30).output[:MAX_PROJECT_CHARS]
        text = f"{statement}\n{project}"
        context_id = recognition = None
        if self._use_contexts:
            context_id, recognition = self._find_context(statement, project)
            notes = self._store.in_context(context_id, text, MAX_NOTES) if context_id else []
        else:
            notes = self._store.search(text, MAX_NOTES)
        attempt = solve(_with_notes(statement, notes), self._model, sandbox, self._limits)
        return Run(statement, project, context_id, notes, attempt, recognition)

    def learn(self, run: Run, solved: bool, feedback: str) -> Completion | None:
        if not self._store:
            return None
        messages = run.attempt.messages
        reflection = reflect(self._model, messages, run.project, run.notes, solved, feedback)
        episode = Episode(run.statement, run.project, messages, solved, feedback)
        self._store.add(episode, reflection.effects, reflection.lessons, run.context_id)
        return reflection.completion

    def _find_context(self, statement: str, project: str) -> tuple[int | None, Completion]:
        found = recognize(self._model, statement, project, self._store.contexts())
        context_id = found.context_id
        if found.new_description:
            context_id = self._store.add_context(found.new_description)
        return context_id, found.completion


def _with_notes(statement: str, notes: list[Note]) -> str:
    if not notes:
        return statement
    lines = [f"{note.id}. ({note.status}) {note.condition}: {note.lesson}" for note in notes]
    return (
        f"{statement}\n\n"
        "Notes from earlier tasks, possibly from other projects. Check whether a note applies here "
        "before you follow it. A candidate has not proven useful yet.\n\n" + "\n".join(lines)
    )
