from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True)
class Message:
    role: Literal["system", "user", "assistant"]
    content: str


@dataclass(frozen=True)
class Completion:
    text: str
    input_tokens: int
    output_tokens: int


class LanguageModel(Protocol):
    """The only place where a model docks on. Plain text in, plain text out."""

    def complete(self, messages: list[Message]) -> Completion: ...
