import json

import pytest
from scripted_model import ScriptedModel

from weltenbaum.harness.learning import MAX_LESSONS, reflect
from weltenbaum.harness.llm import Message
from weltenbaum.harness.store import Lesson, Note

NOTES = [Note(4, "always", "test first", 0, 0), Note(7, "never", "guess", 0, 0)]


def reflect_on(reply: str, solved: bool = True):
    return reflect(ScriptedModel(reply), [], "", NOTES, solved, feedback="")


def test_keeps_a_few_complete_lessons():
    incomplete = [{"condition": "c"}, {"condition": "", "lesson": "l"}, "text"]
    notes = [{"condition": " c ", "lesson": "l"}, *incomplete]
    assert reflect_on(json.dumps({"notes": notes})).lessons == [Lesson("c", "l")]
    many = json.dumps({"notes": [{"condition": "c", "lesson": "l"}] * 9})
    assert len(reflect_on(f"```json\n{many}\n```").lessons) == MAX_LESSONS


@pytest.mark.parametrize("reply", ["", "Nothing to add.", "} {", '{"notes": ', '{"notes": 3, "effects": []}'])
def test_unusable_reply_teaches_nothing(reply):
    reflection = reflect_on(reply)
    assert reflection.lessons == []
    assert reflection.effects == {4: None, 7: None}


def test_instructions_of_the_solving_loop_are_replaced():
    model = ScriptedModel("{}")
    messages = [Message("system", "Only commands."), Message("user", "Do it."), Message("assistant", "SUBMIT")]
    reflect(model, messages, "", [], solved=True, feedback="")
    assert [message.role for message in model.seen] == ["system", "user", "assistant", "user"]
    assert "Only commands." not in model.seen[0].content


def test_test_result_overrules_what_the_model_claims():
    reply = json.dumps({"effects": {"4": "helped", "7": "misled", "99": "helped"}})
    assert reflect_on(reply, solved=True).effects == {4: "helped", 7: None}
    assert reflect_on(reply, solved=False).effects == {4: None, 7: "misled"}
