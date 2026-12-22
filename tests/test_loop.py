from scripted_model import ScriptedModel, bash

from weltenbaum.harness.loop import Limits, solve
from weltenbaum.harness.sandbox import TIMEOUT_EXIT_CODE, CommandResult


class FakeSandbox:
    def __init__(self, result: CommandResult = CommandResult(0, "done")):
        self.commands: list[str] = []
        self._result = result

    def run(self, command: str, timeout: int) -> CommandResult:
        self.commands.append(command)
        return self._result


def test_runs_commands_until_submit():
    sandbox = FakeSandbox()
    model = ScriptedModel(bash("ls"), "Now the second one.\n" + bash("cat a\ncat b"), "SUBMIT")

    attempt = solve("Do it.", model, sandbox)

    assert sandbox.commands == ["ls\n", "cat a\ncat b\n"]
    assert attempt.submitted
    assert (attempt.steps, attempt.input_tokens, attempt.output_tokens) == (3, 30, 6)
    assert model.seen[1].content == "Do it."
    assert model.seen[-1].content == "Exit code 0.\ndone"


def test_step_limit_ends_the_attempt_without_submission():
    sandbox = FakeSandbox()
    attempt = solve("Do it.", ScriptedModel(*[bash("ls")] * 5), sandbox, Limits(max_steps=2))
    assert not attempt.submitted
    assert len(sandbox.commands) == 2


def test_unclear_replies_run_nothing_but_cost_a_step():
    sandbox = FakeSandbox()
    model = ScriptedModel("I would look around.", bash("ls") + "\n" + bash("rm x"), "SUBMIT")

    attempt = solve("Do it.", model, sandbox)

    assert sandbox.commands == []
    assert attempt.steps == 3
    assert "had 0 bash code blocks" in attempt.messages[3].content
    assert "had 2 bash code blocks" in attempt.messages[5].content


def test_model_is_told_about_timeouts_and_left_out_output():
    sandbox = FakeSandbox(CommandResult(TIMEOUT_EXIT_CODE, "a" * 50 + "b" * 50))
    model = ScriptedModel(bash("sleep 99"), "SUBMIT")
    solve("Do it.", model, sandbox, Limits(command_timeout=5, max_output_chars=20))
    assert model.seen[-1].content == (
        "Stopped after 5 seconds.\n" + "a" * 10 + "\n[80 characters left out]\n" + "b" * 10
    )
