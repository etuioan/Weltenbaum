import json
from pathlib import Path

import pytest
from scripted_model import ScriptedModel, bash

from weltenbaum.benchmark.grading import grade
from weltenbaum.benchmark.run import run_stream
from weltenbaum.benchmark.tasks import load_tasks
from weltenbaum.harness.loop import Limits
from weltenbaum.harness.sandbox import pack

pytestmark = pytest.mark.docker

TASKS = {task.id: task for task in load_tasks(Path(__file__).parents[1] / "tasks" / "dev")}
TASK = TASKS["till_brook/discount"]


def write_solution(name: str) -> str:
    return bash(f"cat >> {TASK.target} <<'EOF'\n\n\n{TASK.solutions[name]}EOF")


def test_stream_grades_and_logs_every_task(tmp_path):
    model = ScriptedModel(
        write_solution("reference"), "SUBMIT",
        write_solution("naive"), "SUBMIT",
        write_solution("reference"), bash("ls"),
    )  # fmt: skip

    results = run_stream([TASK] * 3, model, tmp_path / "run", Limits(max_steps=2))

    outcomes = [(result.solved, result.submitted) for result in results]
    assert outcomes == [(True, True), (False, True), (False, False)]
    lines = (tmp_path / "run" / "transcripts.jsonl").read_text().splitlines()
    transcripts = [json.loads(line) for line in lines]
    assert len(transcripts) == 3
    assert "test_rounds_down_to_whole_cents" in transcripts[1]["feedback"]


def test_model_cannot_see_hidden_test_or_context(tmp_path):
    model = ScriptedModel(bash("find / -name '*hidden*' -path '*test*' 2>/dev/null; env; ls -A"), "SUBMIT")
    run_stream([TASK], model, tmp_path / "run")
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
