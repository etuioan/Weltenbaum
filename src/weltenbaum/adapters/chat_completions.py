import json
import time
import urllib.error
import urllib.request
from dataclasses import asdict
from urllib.parse import urlsplit

from ..harness.llm import Completion, Message

TIMEOUT_SECONDS = 300
RETRY_WAITS = (2, 10, 40)


class ModelError(RuntimeError):
    pass


class ChatCompletionsModel:
    """Any server with the OpenAI chat completions format, in the cloud or on this computer."""

    def __init__(self, base_url: str, model: str, api_key: str | None = None):
        address = urlsplit(base_url)
        if address.scheme != "https" and address.hostname not in ("localhost", "127.0.0.1"):
            raise ValueError("The base URL needs https unless the server runs on this computer")
        self._url = f"{base_url.rstrip('/')}/chat/completions"
        self._model = model
        self._api_key = api_key

    def complete(self, messages: list[Message]) -> Completion:
        body = {"model": self._model, "messages": [asdict(message) for message in messages]}
        reply = self._post(json.dumps(body).encode())
        try:
            text = reply["choices"][0]["message"]["content"] or ""
            usage = reply["usage"]
            return Completion(text, usage["prompt_tokens"], usage["completion_tokens"])
        except (KeyError, IndexError, TypeError) as error:
            raise ModelError(f"The server sent an unexpected reply: {str(reply)[:500]}") from error

    def _post(self, body: bytes) -> dict:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        request = urllib.request.Request(self._url, body, headers)
        for wait in (*RETRY_WAITS, None):
            try:
                with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                    return json.load(response)
            except urllib.error.HTTPError as error:
                problem = f"HTTP {error.code}: {error.read().decode(errors='replace')[:500]}"
                if error.code != 429 and error.code < 500:
                    break
            except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
                problem = str(error)
            if wait is not None:
                time.sleep(wait)
        raise ModelError(f"No answer from the model. {problem}")
