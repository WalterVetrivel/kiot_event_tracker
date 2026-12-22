from collections.abc import AsyncIterator
from typing import Annotated, Any, Literal

from fastapi import APIRouter, File, Request, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, StringConstraints

from app.api.deps import Database, SignedIn
from app.api.events import NewEvent
from app.api.shapes import EventDetails, describe
from app.assistant import chat
from app.assistant.models import LOCAL, NO_KEY, NO_LOCAL_MODEL, local_models
from app.config import get_settings
from app.errors import ApiError
from app.models import ChatMessage, Proposal
from app.services import events as rules
from app.services import files, proposals

router = APIRouter(tags=["assistant"])


class GroqStatus(BaseModel):
    ready: bool
    model: str
    problem: str | None


class OllamaStatus(BaseModel):
    ready: bool
    models: list[str]
    problem: str | None


class AiStatus(BaseModel):
    mode: Literal["groq", "ollama"]
    local_model: str | None
    groq: GroqStatus
    ollama: OllamaStatus


class AiMode(BaseModel):
    mode: Literal["groq", "ollama"]
    model: str | None = Field(default=None, max_length=200)


class AiChoice(BaseModel):
    mode: Literal["groq", "ollama"]
    local_model: str | None


class Citation(BaseModel):
    """An event, or a passage of a file when `document_id` is given."""

    n: int
    event_id: int
    title: str
    document_id: int | None = None
    page: int | None = None
    text: str | None = None


class Change(BaseModel):
    field: str
    before: str | None
    after: str | None


class ProposalOut(BaseModel):
    id: str
    tool: Literal[
        "create_event",
        "update_event",
        "delete_event",
        "review_event",
        "assign_team",
        "upload_document",
    ]
    event_id: int | None
    summary: str
    changes: list[Change]
    values: dict[str, Any]
    state: Literal["waiting", "approved", "rejected", "expired"]
    expires_at: str


class ReportCard(BaseModel):
    id: int
    question: str
    status: Literal["draft", "running", "ready", "failed"]


class MessageOut(BaseModel):
    id: int
    role: Literal["user", "assistant"]
    text: str
    citations: list[Citation]
    model: str | None
    local: bool
    at: str
    proposals: list[ProposalOut]
    reports: list[ReportCard]


class Chat(BaseModel):
    messages: list[MessageOut]
    waiting: list[ProposalOut]  # Cards that belong to no message, after a failed answer


class StagedFileOut(BaseModel):
    staged_file_id: str
    name: str


class Question(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
    staged_file_ids: list[str] = Field(default=[], max_length=5)


def describe_proposal(proposal: Proposal) -> ProposalOut:
    return ProposalOut(
        id=proposal.id,
        tool=proposal.tool,
        event_id=proposal.event_id,
        summary=proposal.arguments["summary"],
        changes=proposal.arguments["changes"],
        values=proposal.arguments["values"],
        state=proposals.current_state(proposal),
        expires_at=proposal.expires_at,
    )


def describe_message(message: ChatMessage) -> MessageOut:
    model = message.model or ""
    return MessageOut(
        id=message.id,
        role=message.role,
        text=message.content,
        citations=message.citations,
        model=model.removeprefix(LOCAL) or None,
        local=model.startswith(LOCAL),
        at=message.created_at,
        proposals=[describe_proposal(proposal) for proposal in message.proposals],
        reports=[
            ReportCard(id=report.id, question=report.question, status=report.status)
            for report in message.reports
        ],
    )


@router.get("/ai/status")
async def ai_status(person: SignedIn) -> AiStatus:
    settings = get_settings()
    has_key = bool(settings.groq_api_key.get_secret_value().strip())
    models: list[str] = []
    problem = None
    try:
        models = await local_models()
        problem = None if models else NO_LOCAL_MODEL
    except ApiError as error:
        problem = error.message
    return AiStatus(
        mode=person.ai_mode,
        local_model=person.local_model,
        groq=GroqStatus(
            ready=has_key, model=settings.groq_model, problem=None if has_key else NO_KEY
        ),
        ollama=OllamaStatus(ready=bool(models), models=models, problem=problem),
    )


@router.put("/ai/mode")
async def set_ai_mode(db: Database, person: SignedIn, body: AiMode) -> AiChoice:
    if body.mode == "ollama":
        models = await local_models()
        if body.model not in models:
            raise ApiError(
                422,
                "validation_failed",
                "This model is not installed, or it cannot use tools. Choose another one.",
            )
        person.local_model = body.model
    person.ai_mode = body.mode
    db.commit()
    return AiChoice(mode=person.ai_mode, local_model=person.local_model)


@router.get("/chat")
def read_chat(db: Database, person: SignedIn) -> Chat:
    messages, waiting = chat.latest(db, person)
    return Chat(
        messages=[describe_message(message) for message in messages],
        waiting=[describe_proposal(proposal) for proposal in waiting],
    )


@router.delete("/chat", status_code=204)
def clear_chat(db: Database, person: SignedIn) -> None:
    chat.clear(db, person)


@router.post("/chat/files", status_code=201)
def attach_file(
    db: Database, person: SignedIn, file: Annotated[UploadFile, File()]
) -> StagedFileOut:
    staged = files.stage_file(db, person, file.file, file.filename or "")
    return StagedFileOut(staged_file_id=staged.id, name=staged.original_name)


@router.post(
    "/chat/messages",
    response_class=StreamingResponse,
    responses={200: {"content": {"text/event-stream": {}}, "description": "The answer"}},
)
def send_message(
    request: Request, db: Database, person: SignedIn, body: Question
) -> StreamingResponse:
    """Events: status, text, clear, citations, done, and error if it fails part-way."""
    engine, person_id = request.app.state.engine, person.id

    async def stream() -> AsyncIterator[str]:
        async for kind, data in chat.answer(engine, person_id, body.text, body.staged_file_ids):
            yield chat.as_stream(kind, data)

    return StreamingResponse(
        stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}
    )


@router.post("/proposals/{proposal_id}/approve")
def approve_proposal(
    request: Request,
    db: Database,
    person: SignedIn,
    proposal_id: str,
    body: NewEvent | None = None,
) -> EventDetails | None:
    """Returns the changed event, or nothing when it was deleted."""
    person_id = person.id
    db.rollback()  # The change uses a connection of its own.
    edited = body.model_dump() if body else None
    event_id = proposals.approve(request.app.state.engine, person_id, proposal_id, edited)
    request.app.state.worker.wake.set()
    if event_id is None:
        return None
    return describe(db, person, rules.get_event(db, person, event_id))


@router.post("/proposals/{proposal_id}/reject", status_code=204)
def reject_proposal(db: Database, person: SignedIn, proposal_id: str) -> None:
    proposals.reject(db, person, proposal_id)
