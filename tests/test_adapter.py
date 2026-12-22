import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from weltenbaum.adapters import chat_completions
from weltenbaum.adapters.chat_completions import ChatCompletionsModel, ModelError
from weltenbaum.benchmark.pilot import BudgetedModel, BudgetExceeded
from weltenbaum.harness.llm import Completion, Message

GOOD = {"choices": [{"message": {"content": "hi"}}], "usage": {"prompt_tokens": 7, "completion_tokens": 2}}


@pytest.fixture
def server(monkeypatch):
    monkeypatch.setattr(chat_completions, "RETRY_WAITS", (0, 0))

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.server.requests.append((self.path, self.headers["Authorization"], body))
            status, reply = self.server.replies.pop(0)
            self.send_response(status)
            self.end_headers()
            self.wfile.write(json.dumps(reply).encode())

        def log_message(self, *args):
            pass

    with HTTPServer(("127.0.0.1", 0), Handler) as running:
        running.requests, running.replies = [], []
        threading.Thread(target=running.serve_forever, daemon=True).start()
        yield running
        running.shutdown()


def ask(server) -> Completion:
    model = ChatCompletionsModel(f"http://127.0.0.1:{server.server_port}/v1/", "small", "secret")
    return model.complete([Message("user", "hello")])


def test_sends_the_messages_and_reads_the_reply(server):
    server.replies = [(200, GOOD)]
    assert ask(server) == Completion("hi", 7, 2)
    body = {"model": "small", "messages": [{"role": "user", "content": "hello"}]}
    assert server.requests == [("/v1/chat/completions", "Bearer secret", body)]


def test_retries_only_when_it_can_help(server):
    server.replies = [(429, {}), (503, {}), (200, GOOD)]
    assert ask(server).text == "hi"
    server.replies = [(401, {"error": "bad key"}), (200, GOOD)]
    with pytest.raises(ModelError, match="HTTP 401"):
        ask(server)
    assert len(server.requests) == 4


@pytest.mark.parametrize("url", ["http://example.com/v1", "http://localhost.example.com/v1"])
def test_key_is_never_sent_unencrypted_over_the_network(url):
    with pytest.raises(ValueError):
        ChatCompletionsModel(url, "small", "secret")


def test_budget_stops_further_calls():
    class Expensive:
        def complete(self, messages):
            return Completion("", input_tokens=1_000_000, output_tokens=100_000)

    model = BudgetedModel(Expensive(), input_price=1, output_price=10, max_cost=3)
    model.complete([])
    model.complete([])
    with pytest.raises(BudgetExceeded):
        model.complete([])
    assert model.cost == 4
