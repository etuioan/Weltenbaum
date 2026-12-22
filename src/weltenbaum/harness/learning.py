import json
import logging
from dataclasses import dataclass

from .llm import Completion, LanguageModel, Message
from .loop import shorten
from .store import Effect, Lesson, Note

MAX_LESSONS = 3
MAX_FIELD_CHARS = 500
MAX_FEEDBACK_CHARS = 8_000

_SYSTEM_PROMPT = "You look back at a finished programming task and note what is worth remembering."

_PROMPT = """\
The task is over, don't run any more commands. {outcome}

{feedback}

These were the project files before you started:

{project}

Write down what helps with later tasks. Only write what you learned from this task and what the \
project files don't already say. At most {max_lessons} notes, none is fine. Don't repeat notes you were given.

For every note you were given and that made a difference, say whether it helped or misled you.

Reply with this JSON and nothing else:

{{"notes": [{{"condition": "when this applies and which signs in the project show it", "lesson": "what to do"}}], \
"effects": {{"<number of the given note>": "helped" or "misled"}}}}"""

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Reflection:
    lessons: list[Lesson]
    effects: dict[int, Effect | None]
    completion: Completion


def reflect(
    model: LanguageModel,
    messages: list[Message],
    project: str,
    loaded: list[Note],
    solved: bool,
    feedback: str,
) -> Reflection:
    prompt = _PROMPT.format(
        outcome="All tests passed." if solved else "It was not solved.",
        feedback=shorten(feedback, MAX_FEEDBACK_CHARS),
        project=project,
        max_lessons=MAX_LESSONS,
    )
    # The system prompt of the solving loop only allows commands and SUBMIT.
    transcript = [message for message in messages if message.role != "system"]
    completion = model.complete([Message("system", _SYSTEM_PROMPT), *transcript, Message("user", prompt)])
    reply = _parse(completion.text)
    return Reflection(_lessons(reply), _effects(reply, loaded, solved), completion)


def _parse(text: str) -> dict[str, object]:
    try:
        reply = json.loads(text[text.find("{") : text.rfind("}") + 1])
    except json.JSONDecodeError:
        log.warning("Nothing learned, the reply was not valid JSON")
        return {}
    return reply


def _lessons(reply: dict[str, object]) -> list[Lesson]:
    notes = reply.get("notes")
    if not isinstance(notes, list):
        return []
    lessons = []
    for note in notes:
        fields = [note.get("condition"), note.get("lesson")] if isinstance(note, dict) else []
        if fields and all(isinstance(field, str) and field.strip() for field in fields):
            lessons.append(Lesson(*(field.strip()[:MAX_FIELD_CHARS] for field in fields)))
    return lessons[:MAX_LESSONS]


def _effects(reply: dict[str, object], loaded: list[Note], solved: bool) -> dict[int, Effect | None]:
    claims = reply.get("effects")
    if not isinstance(claims, dict):
        claims = {}
    # The model only names the note. Whether it can have helped or misled is up to the test result.
    possible: Effect = "helped" if solved else "misled"
    return {note.id: possible if claims.get(str(note.id)) == possible else None for note in loaded}
