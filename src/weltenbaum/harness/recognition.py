import logging
from dataclasses import dataclass

from .llm import Completion, LanguageModel, Message
from .replies import parse_json_object
from .store import Context

MAX_DESCRIPTION_CHARS = 500

_PROMPT = """\
A context is a situation with its own unwritten rules. Projects with the same code can belong to \
different contexts, for example because different people use them. Which context does this task belong to?

Known contexts:
{contexts}

Task:
{statement}

Project files:
{project}

Look at the data in the project files, not only at the code. First name the signs that tell who uses \
this project and what kind of place that is, in one short sentence. Then decide.

If the signs fit a known context: {{"signs": "...", "context": <its number>}}.
If they fit none of them: {{"signs": "...", "context": "new", "description": "..."}}. The description says \
in one sentence what kind of business or place uses the project. Leave out what the software does, other \
places use the same software.
If there are no such signs: {{"signs": "", "context": "unclear"}}.

Reply with the JSON and nothing else."""

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Recognition:
    """A known context, the description of a new one, or neither if it is unclear."""

    context_id: int | None
    new_description: str | None
    completion: Completion


def recognize(model: LanguageModel, statement: str, project: str, known: list[Context]) -> Recognition:
    contexts = "\n".join(f"{context.id}. {context.description}" for context in known) or "none yet"
    prompt = _PROMPT.format(contexts=contexts, statement=statement, project=project)
    completion = model.complete([Message("user", prompt)])
    reply = parse_json_object(completion.text) or {}
    answer = reply.get("context")
    known_ids = {str(context.id): context.id for context in known}
    if str(answer) in known_ids:
        return Recognition(known_ids[str(answer)], None, completion)
    if answer in (None, "unclear"):
        if answer is None:
            log.warning("Context counts as unclear, the reply was not usable")
        return Recognition(None, None, completion)
    # Small models invent a number or forget the description when they mean a new context.
    description = str(reply.get("description") or reply.get("signs") or "").strip()
    return Recognition(None, description[:MAX_DESCRIPTION_CHARS] or None, completion)
