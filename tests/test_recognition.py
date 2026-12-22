import json

import pytest
from scripted_model import ScriptedModel

from weltenbaum.harness.core import Harness
from weltenbaum.harness.recognition import recognize
from weltenbaum.harness.sandbox import CommandResult
from weltenbaum.harness.store import Context, KnowledgeStore

KNOWN = [Context(1, "a bakery"), Context(2, "a library")]


def recognize_from(reply: str) -> tuple[int | None, str | None]:
    result = recognize(ScriptedModel(reply), "Do it.", "", KNOWN)
    return result.context_id, result.new_description


def test_reads_all_three_answers():
    assert recognize_from('{"context": 2}') == (2, None)
    assert recognize_from('```json\n{"context": "2"}\n```') == (2, None)
    assert recognize_from('{"context": "new", "description": " a ferry "}') == (None, "a ferry")
    assert recognize_from('{"signs": "a ferry", "context": 9}') == (None, "a ferry")
    assert recognize_from('{"context": "unclear", "signs": "code"}') == (None, None)


@pytest.mark.parametrize("reply", ["", "It is the bakery.", '{"context": 9}', '{"context": "new"}'])
def test_unusable_answers_count_as_unclear(reply):
    assert recognize_from(reply) == (None, None)


class EmptySandbox:
    def run(self, command: str, timeout: int) -> CommandResult:
        return CommandResult(0, "")


def test_only_notes_of_the_recognised_context_are_loaded(tmp_path):
    def learned(lesson: str) -> str:
        return json.dumps({"notes": [{"condition": "always", "lesson": lesson}]})

    model = ScriptedModel(
        '{"context": "new", "description": "a bakery"}', "SUBMIT", learned("round down"),
        '{"context": "new", "description": "a hardware store"}', "SUBMIT", learned("round up"),
        '{"context": 1}', "SUBMIT", "{}",
        '{"context": "unclear"}', "SUBMIT", "{}",
    )  # fmt: skip
    with KnowledgeStore(tmp_path / "knowledge.db") as store:
        harness = Harness(model, store, use_contexts=True)
        runs = []
        for _ in range(4):
            runs.append(harness.solve("Add a price function.", EmptySandbox()))
            harness.learn(runs[-1], solved=False, feedback="")

    assert [run.context_id for run in runs] == [1, 2, 1, None]
    assert [[note.lesson for note in run.notes] for run in runs] == [[], [], ["round down"], []]
    assert "1. a bakery\n2. a hardware store" in model.calls[6][0].content
