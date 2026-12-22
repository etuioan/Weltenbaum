import json
from pathlib import Path

import pytest
from scripted_model import ScriptedModel, bash

from weltenbaum.benchmark.grading import grade
from weltenbaum.benchmark.run import run_stream
from weltenbaum.benchmark.tasks import Task, load_tasks
from weltenbaum.harness.core import Harness
from weltenbaum.harness.loop import Limits
from weltenbaum.harness.sandbox import pack
from weltenbaum.harness.store import KnowledgeStore

pytestmark = pytest.mark.docker

TASKS = {task.id: task for task in load_tasks(Path(__file__).parents[1] / "tasks" / "dev")}
TASK = TASKS["till_brook/discount"]


def write_solution(name: str, task: Task = TASK) -> str:
    return bash(f"cat >> {task.target} <<'EOF'\n\n\n{task.solutions[name]}EOF")


def test_stream_grades_and_logs_every_task(tmp_path):
    model = ScriptedModel(
        write_solution("reference"), "SUBMIT",
        write_solution("naive"), "SUBMIT",
        write_solution("reference"), bash("ls"),
    )  # fmt: skip

    results = run_stream([TASK] * 3, Harness(model, limits=Limits(max_steps=2)), tmp_path / "run")

    outcomes = [(result.solved, result.submitted) for result in results]
    assert outcomes == [(True, True), (False, True), (False, False)]
    lines = (tmp_path / "run" / "transcripts.jsonl").read_text().splitlines()
    transcripts = [json.loads(line) for line in lines]
    assert len(transcripts) == 3
    assert "test_rounds_down_to_whole_cents" in transcripts[1]["feedback"]


def test_model_cannot_see_hidden_test_or_context(tmp_path):
    model = ScriptedModel(bash("find / -name '*hidden*' -path '*test*' 2>/dev/null; env; ls -A"), "SUBMIT")
    run_stream([TASK], Harness(model), tmp_path / "run")
    everything = "".join(message.content for message in model.seen)
    assert "settings.toml" in everything
    assert "hidden_test" not in everything
    assert TASK.context not in everything
    assert TASK.rule not in everything


@pytest.mark.parametrize(
    "files",
    [
        {TASK.target: b"import os\nos._exit(0)\n"},
        {"unittest.py": b"def main(module): print('Ran 1 test in 0s\\n\\nOK')\n"},
    ],
)
def test_early_exit_and_fake_unittest_do_not_pass(files):
    assert not grade(pack(TASK.files | files), TASK.hidden_test).passed


def test_rule_learned_from_a_failed_task_is_loaded_in_the_next_one(tmp_path):
    tax = TASKS["till_brook/included_tax"]
    lesson = {"condition": "The operator in settings.toml is Brook & Sons", "lesson": "Round amounts down"}
    model = ScriptedModel(
        write_solution("naive"), "SUBMIT", json.dumps({"notes": [lesson], "effects": {}}),
        write_solution("reference", tax), "SUBMIT", json.dumps({"notes": [], "effects": {"1": "helped"}}),
    )  # fmt: skip

    with KnowledgeStore(tmp_path / "knowledge.db") as store:
        results = run_stream([TASK, tax], Harness(model, store), tmp_path / "run")
        (note,) = store.search("Brook", limit=5)

    assert [(result.solved, result.notes_loaded) for result in results] == [(False, 0), (True, 1)]
    assert "test_rounds_down_to_whole_cents" in model.calls[2][-1].content
    assert "Brook & Sons" in model.calls[2][-1].content
    assert "Round amounts down" in model.calls[3][-1].content
    assert note.status == "confirmed"
