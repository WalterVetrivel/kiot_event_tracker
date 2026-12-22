"""Groq and Ollama behind one interface: send messages and tools, get text or tool calls."""

import json
from collections.abc import AsyncIterator
from contextlib import suppress
from dataclasses import dataclass, field
from typing import Any, Protocol
from urllib.parse import urlsplit, urlunsplit

import httpx

from app.config import get_settings
from app.errors import ApiError
from app.models import User

ANSWER_TOKENS = 2000
LOCAL_CONTEXT = 16_384
LOCAL = "ollama/"  # Comes before the name of a local model wherever a name is saved.

NO_KEY = "Groq needs a key. Add GROQ_API_KEY to the .env file and start the app again."
START_OLLAMA = (
    "Ollama is not running. Open the Ollama app on this laptop, or run “ollama serve” in a"
    " terminal, and try again."
)
NO_LOCAL_MODEL = (
    "Ollama has no model that can use the assistant's tools. Run “ollama pull qwen3.5” and try"
    " again."
)


@dataclass(frozen=True)
class Call:
    """A tool the model asked for."""

    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class Message:
    role: str  # system, user, assistant or tool
    text: str = ""
    calls: list[Call] = field(default_factory=list)
    answers: Call | None = None  # For a tool's result: the call it belongs to


class Model(Protocol):
    name: str  # As it is saved with each answer
    local: bool  # Local models may also read attendance sheets

    def reply(self, messages: list[Message], tools: list[dict]) -> AsyncIterator[str | Call]: ...


class LimitReached(ApiError):
    def __init__(self, seconds: int) -> None:
        wait = f"{seconds} seconds" if seconds < 120 else f"{round(seconds / 60)} minutes"
        super().__init__(
            429,
            "ai_limit",
            f"Groq's limit is reached. Try again in {wait}, or switch to Ollama.",
            retry_after=seconds,
        )


def unavailable(message: str) -> ApiError:
    return ApiError(503, "ai_unavailable", message)


def read_arguments(text: str) -> dict[str, Any]:
    with suppress(ValueError):
        found = json.loads(text or "{}")
        if isinstance(found, dict):
            return found
    return {}


class GroqModel:
    local = False

    def __init__(self) -> None:
        settings = get_settings()
        self.key = settings.groq_api_key.get_secret_value().strip()
        self.name = settings.groq_model
        if not self.key:
            raise unavailable(NO_KEY)

    async def reply(self, messages: list[Message], tools: list[dict]) -> AsyncIterator[str | Call]:
        import groq

        options: dict[str, Any] = {}
        if tools:
            options["tools"] = [{"type": "function", "function": tool} for tool in tools]
        if "gpt-oss" in self.name:
            options |= {"reasoning_effort": "medium", "include_reasoning": False}
        # Without retries of its own, because the app shows the person what it waits for.
        async with groq.AsyncGroq(api_key=self.key, max_retries=0, timeout=60) as client:
            for attempt in (1, 2):
                started = False
                calls: dict[int, dict[str, str]] = {}
                try:
                    stream = await client.chat.completions.create(
                        model=self.name,
                        messages=[for_groq(message) for message in messages],
                        max_completion_tokens=ANSWER_TOKENS,
                        temperature=0.2 if attempt == 1 else 0.6,
                        stream=True,
                        **options,
                    )
                    async for chunk in stream:
                        if not chunk.choices:
                            continue
                        delta = chunk.choices[0].delta
                        if delta.content:
                            started = True
                            yield delta.content
                        for part in delta.tool_calls or []:
                            call = calls.setdefault(part.index, {"id": "", "name": "", "text": ""})
                            call["id"] = part.id or call["id"]
                            if part.function:
                                call["name"] = part.function.name or call["name"]
                                call["text"] += part.function.arguments or ""
                    break
                except groq.RateLimitError as error:
                    raise LimitReached(retry_seconds(error.response.headers)) from None
                except (groq.AuthenticationError, groq.PermissionDeniedError):
                    raise unavailable(
                        "Groq did not accept the key. Check GROQ_API_KEY in the .env file."
                    ) from None
                except groq.APIConnectionError:
                    raise unavailable(
                        "Groq cannot be reached. Check the internet connection, or switch to"
                        " Ollama."
                    ) from None
                except groq.APIError as error:
                    # The model sometimes writes a tool call that Groq cannot read.
                    if attempt == 1 and not started and "tool" in str(error).lower():
                        continue
                    raise unavailable(groq_problem(error)) from None
        for index, call in sorted(calls.items()):
            yield Call(call["id"] or f"call_{index}", call["name"], read_arguments(call["text"]))


def groq_problem(error: Exception) -> str:
    match getattr(error, "status_code", None):
        case 404:
            return "Groq no longer offers this model. Set another one as GROQ_MODEL in .env."
        case 413:
            return "This question needs more text than Groq accepts. Ask about fewer files."
    return "Groq could not answer. Try again in a moment, or switch to Ollama."


def retry_seconds(headers: httpx.Headers) -> int:
    try:
        return max(1, min(round(float(headers.get("retry-after", ""))), 24 * 3600))
    except ValueError:
        return 60


def for_groq(message: Message) -> dict[str, Any]:
    if message.answers:
        return {
            "role": "tool",
            "tool_call_id": message.answers.id,
            "name": message.answers.name,
            "content": message.text,
        }
    shaped: dict[str, Any] = {"role": message.role, "content": message.text}
    if message.calls:
        shaped["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
            }
            for call in message.calls
        ]
    return shaped


def ollama_client(seconds: float):
    """Talks to the laptop directly, without a proxy that could carry the text elsewhere."""
    import ollama

    address = urlsplit(get_settings().ollama_url)
    if address.hostname == "localhost":  # Windows tries IPv6 first and waits for it.
        address = address._replace(netloc=address.netloc.replace("localhost", "127.0.0.1"))
    return ollama.AsyncClient(
        host=urlunsplit(address), timeout=httpx.Timeout(seconds, connect=3), trust_env=False
    )


async def local_models() -> list[str]:
    """Installed models that can use tools. Ollama's cloud models are left out, because they
    would send file text away from the laptop."""
    client = ollama_client(10)
    found = []
    try:
        for model in (await client.list()).models:
            name = model.model or ""
            # A cloud model is only a small note on disk that points to a server.
            if name.endswith(("-cloud", ":cloud")) or (model.size or 0) < 1_000_000:
                continue
            if "tools" in ((await client.show(name)).capabilities or []):
                found.append(name)
    except Exception:  # The library raises its own, httpx's and Python's connection errors.
        raise unavailable(START_OLLAMA) from None
    return sorted(found)


class OllamaModel:
    local = True

    def __init__(self, model: str) -> None:
        self.model = model
        self.name = LOCAL + model

    async def reply(self, messages: list[Message], tools: list[dict]) -> AsyncIterator[str | Call]:
        import ollama

        client = ollama_client(300)
        count = 0
        try:
            stream = await client.chat(
                model=self.model,
                messages=[for_ollama(message) for message in messages],
                tools=[{"type": "function", "function": tool} for tool in tools] or None,
                think=False,
                stream=True,
                options={
                    "num_ctx": LOCAL_CONTEXT,
                    "num_predict": ANSWER_TOKENS,
                    "temperature": 0.2,
                },
            )
            async for part in stream:
                if part.message.content:
                    yield part.message.content
                for call in part.message.tool_calls or []:
                    count += 1
                    yield Call(
                        f"call_{count}", call.function.name, dict(call.function.arguments or {})
                    )
        except ollama.ResponseError as error:
            if error.status_code == 404:
                raise unavailable(
                    f"{self.model} is not installed any more. Choose another model."
                ) from None
            raise unavailable(
                f"{self.model} could not answer. It may need more memory than is free, so try a"
                " smaller model."
            ) from None
        except httpx.TimeoutException:
            raise unavailable(
                f"{self.model} took too long. Try a smaller model or a shorter question."
            ) from None
        except (ConnectionError, httpx.HTTPError):
            raise unavailable(START_OLLAMA) from None


def for_ollama(message: Message) -> dict[str, Any]:
    shaped: dict[str, Any] = {"role": message.role, "content": message.text}
    if message.answers:
        shaped["tool_name"] = message.answers.name
    if message.calls:
        shaped["tool_calls"] = [
            {"function": {"name": call.name, "arguments": call.arguments}} for call in message.calls
        ]
    return shaped


def model_for(person: User) -> Model:
    """The model this person chose. It never moves from one to the other by itself."""
    if person.ai_mode == "ollama":
        if not person.local_model:
            raise unavailable("Choose a local model at the top of the assistant.")
        return OllamaModel(person.local_model)
    return GroqModel()


async def full_reply(model: Model, messages: list[Message]) -> str:
    """The whole answer at once, for work that is not shown word by word."""
    return "".join([part async for part in model.reply(messages, []) if isinstance(part, str)])
