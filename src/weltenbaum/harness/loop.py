import re
from dataclasses import dataclass, field

from .llm import LanguageModel, Message
from .sandbox import CommandResult, Sandbox

SYSTEM_PROMPT = """\
You are a software engineer. The project you work on is in the current directory.

Every reply contains exactly one command in a bash code block:

```bash
ls
```

The command is run and you get its output. Commands don't share shell state, so a `cd` only \
lasts for one command. There is no internet access.

When the task is done, reply with the single word SUBMIT and no code block. You can submit once."""

FORMAT_REMINDER = (
    "Nothing was run, your reply had {count} bash code blocks. Reply with exactly one, "
    "you get its output before the next one. To hand in, reply with only the word SUBMIT."
)

_BASH_BLOCK = re.compile(r"^```bash[ \t]*\n(.*?)^```[ \t]*$", re.MULTILINE | re.DOTALL)


@dataclass(frozen=True)
class Limits:
    max_steps: int = 30
    command_timeout: int = 60
    max_output_chars: int = 8_000


@dataclass
class Attempt:
    submitted: bool = False
    steps: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    messages: list[Message] = field(default_factory=list)


def solve(statement: str, model: LanguageModel, sandbox: Sandbox, limits: Limits = Limits()) -> Attempt:
    attempt = Attempt(messages=[Message("system", SYSTEM_PROMPT), Message("user", statement)])
    while attempt.steps < limits.max_steps:
        completion = model.complete(list(attempt.messages))
        attempt.steps += 1
        attempt.input_tokens += completion.input_tokens
        attempt.output_tokens += completion.output_tokens
        attempt.messages.append(Message("assistant", completion.text))

        if completion.text.strip() == "SUBMIT":
            attempt.submitted = True
            break
        commands = _BASH_BLOCK.findall(completion.text)
        if len(commands) == 1:
            result = sandbox.run(commands[0], limits.command_timeout)
            answer = _describe(result, limits)
        else:
            answer = FORMAT_REMINDER.format(count=len(commands))
        attempt.messages.append(Message("user", answer))
    return attempt


def _describe(result: CommandResult, limits: Limits) -> str:
    if result.timed_out:
        status = f"Stopped after {limits.command_timeout} seconds."
    else:
        status = f"Exit code {result.exit_code}."
    return f"{status}\n{shorten(result.output, limits.max_output_chars)}"


def shorten(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    return f"{text[:half]}\n[{len(text) - 2 * half} characters left out]\n{text[-half:]}"
