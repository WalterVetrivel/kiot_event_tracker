"""What is sent to Groq and Ollama, and how their answers and failures are read."""

import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from pydantic import SecretStr

from app.assistant.models import (
    Call,
    GroqModel,
    LimitReached,
    Message,
    OllamaModel,
    local_models,
)
from app.config import get_settings
from app.errors import ApiError

TOOL = {"name": "get_event", "description": "Read", "parameters": {"type": "object"}}
TALK = [
    Message("system", "Rules"),
    Message("user", "Which one?"),
    Message("assistant", "", calls=[Call("c1", "get_event", {"event_id": 3})]),
    Message("tool", '{"id":3}', answers=Call("c1", "get_event", {"event_id": 3})),
]


@pytest.fixture
def server(monkeypatch):
    """A small web server that plays Groq and Ollama, and keeps what it was sent."""

    class Handler(BaseHTTPRequestHandler):
        def reply(self) -> None:
            length = int(self.headers.get("content-length") or 0)
            body = json.loads(self.rfile.read(length) or "null")
            playing.asked.append((self.path, body))
            status, headers, content = playing.answer(self.path, body)
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name, value)
            self.send_header("content-length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        do_GET = do_POST = reply

        def log_message(self, *args) -> None:
            pass

    class Playing:
        asked: list = []
        answer = None

    playing = Playing()
    playing.asked = []
    web = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{web.server_port}"
    monkeypatch.setenv("GROQ_BASE_URL", address)
    monkeypatch.setattr(get_settings(), "groq_api_key", SecretStr("test-key"))
    monkeypatch.setattr(get_settings(), "ollama_url", address)
    yield playing
    web.shutdown()


def replies(model, messages=TALK, tools=(TOOL,)):
    async def collect():
        return [part async for part in model.reply(messages, list(tools))]

    return asyncio.run(collect())


def groq_stream(*deltas) -> tuple:
    chunks = [
        {
            "id": "x",
            "object": "chat.completion.chunk",
            "created": 1,
            "model": "m",
            "choices": [{"index": 0, "delta": delta, "finish_reason": None}],
        }
        for delta in deltas
    ]
    body = "".join(f"data: {json.dumps(chunk)}\n\n" for chunk in chunks) + "data: [DONE]\n\n"
    return 200, {"content-type": "text/event-stream"}, body.encode()


def failure(status: int, message: str = "no", **headers) -> tuple:
    named = {name.replace("_", "-"): value for name, value in headers.items()}
    body = json.dumps({"error": {"message": message}}).encode()
    return status, {"content-type": "application/json", **named}, body


def test_groq_text_and_tool_calls(server):

    def part(index, name=None, arguments="", **more):
        function = {"arguments": arguments, **({"name": name} if name else {})}
        return {"tool_calls": [{"index": index, "function": function, **more}]}

    parts = [
        {"content": "Let me "},
        {"content": "look."},
        {
            "tool_calls": [
                {"index": 0, "id": "a", "function": {"name": "get_event", "arguments": '{"ev'}}
            ]
        },
        part(0, arguments='ent_id": 7}'),
        {
            "tool_calls": [
                {"index": 1, "id": "b", "function": {"name": "list_faculty", "arguments": ""}}
            ]
        },
    ]
    server.answer = lambda path, body: groq_stream(*parts)
    assert replies(GroqModel()) == [
        "Let me ",
        "look.",
        Call("a", "get_event", {"event_id": 7}),
        Call("b", "list_faculty", {}),
    ]
    path, body = server.asked[0]
    assert path == "/openai/v1/chat/completions"
    assert body["model"] == "openai/gpt-oss-120b"
    assert body["tools"][0]["function"]["name"] == "get_event"
    call = body["messages"][2]["tool_calls"][0]
    assert (call["id"], json.loads(call["function"]["arguments"])) == ("c1", {"event_id": 3})
    assert body["messages"][3]["tool_call_id"] == "c1"


@pytest.mark.parametrize(
    ("answer", "code", "words"),
    [
        (failure(429, retry_after="42"), "ai_limit", "42 seconds"),
        (failure(401), "ai_unavailable", "Check GROQ_API_KEY"),
        (failure(404), "ai_unavailable", "GROQ_MODEL"),
        (failure(413), "ai_unavailable", "fewer files"),
        (failure(500), "ai_unavailable", "Try again"),
    ],
)
def test_groq_failures(server, answer, code, words):
    server.answer = lambda path, body: answer
    with pytest.raises(ApiError) as caught:
        replies(GroqModel())
    assert caught.value.code == code
    assert words in caught.value.message
    assert len(server.asked) == 1
    if code == "ai_limit":
        assert isinstance(caught.value, LimitReached) and caught.value.retry_after == 42


def test_groq_tries_again_after_a_broken_tool_call(server):
    answers = [
        failure(400, "Failed to call a function (tool_use_failed)"),
        groq_stream({"content": "Hi"}),
    ]
    server.answer = lambda path, body: answers.pop(0)
    assert replies(GroqModel()) == ["Hi"]


def ollama(path, body):
    installed = {
        "qwen3.5:latest": (5_000_000_000, ["completion", "tools", "thinking"]),
        "nomic-embed-text:latest": (270_000_000, ["embedding"]),
        "gemma4:latest": (3_000_000_000, ["completion", "tools", "vision"]),
        "big:cloud": (380, ["completion", "tools"]),
        "other-cloud": (380, ["completion", "tools"]),
        "renamed:latest": (380, ["completion", "tools"]),
    }
    if path == "/api/tags":
        answer = {"models": [{"model": n, "name": n, "size": s} for n, (s, _) in installed.items()]}
    elif path == "/api/show":
        answer = {"capabilities": installed[body["model"]][1], "model_info": {}}
    else:
        call = {"function": {"name": "get_event", "arguments": {"event_id": 7}}}
        lines = [
            {"message": {"role": "assistant", "content": "Hel"}},
            {"message": {"role": "assistant", "content": "lo"}},
            {"message": {"role": "assistant", "content": "", "tool_calls": [call]}},
        ]
        return 200, {}, "\n".join(map(json.dumps, lines)).encode()
    return 200, {"content-type": "application/json"}, json.dumps(answer).encode()


def test_only_installed_models_with_tools_are_offered(server):
    server.answer = ollama
    assert asyncio.run(local_models()) == ["gemma4:latest", "qwen3.5:latest"]


def test_ollama_text_and_tool_calls(server):
    server.answer = ollama
    model = OllamaModel("qwen3.5:latest")
    assert model.name == "ollama/qwen3.5:latest"
    assert replies(model) == ["Hel", "lo", Call("call_1", "get_event", {"event_id": 7})]
    body = server.asked[0][1]
    assert body["messages"][2]["tool_calls"][0]["function"]["arguments"] == {"event_id": 3}
    assert body["messages"][3]["tool_name"] == "get_event"
    assert body["options"]["num_ctx"] == 16_384


def test_ollama_failures(server):
    server.answer = lambda path, body: failure(404)
    with pytest.raises(ApiError, match="not installed any more"):
        replies(OllamaModel("gone"))
    server.answer = lambda path, body: failure(500)
    with pytest.raises(ApiError, match="could not answer"):
        replies(OllamaModel("big"))
    get_settings().ollama_url = "http://localhost:9"
    with pytest.raises(ApiError, match="Ollama is not running"):
        replies(OllamaModel("any"))
