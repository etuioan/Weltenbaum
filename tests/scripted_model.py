from weltenbaum.harness.llm import Completion, Message


class ScriptedModel:
    """Stands in for a real model and gives prepared replies."""

    def __init__(self, *replies: str):
        self._replies = list(replies)
        self.seen: list[Message] = []

    def complete(self, messages: list[Message]) -> Completion:
        self.seen = messages
        return Completion(self._replies.pop(0), input_tokens=10, output_tokens=2)


def bash(command: str) -> str:
    return f"```bash\n{command}\n```"
