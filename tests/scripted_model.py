from weltenbaum.harness.llm import Completion, Message


class ScriptedModel:
    """Stands in for a real model and gives prepared replies."""

    def __init__(self, *replies: str):
        self._replies = list(replies)
        self.calls: list[list[Message]] = []

    @property
    def seen(self) -> list[Message]:
        return self.calls[-1]

    def complete(self, messages: list[Message]) -> Completion:
        self.calls.append(messages)
        return Completion(self._replies.pop(0), input_tokens=10, output_tokens=2)


def bash(command: str) -> str:
    return f"```bash\n{command}\n```"
