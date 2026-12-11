"""The HTTP application. Every route is under /v1; the OpenAPI document is at
/v1/openapi.json, so a deployer can build its own front end from it (ADR 0007).

The case routes are the front ends' way into the case record (ADR 0002). They add what
the person or their helper says, and let the person correct a fact directly, in their own
words. They never let a caller assert a fact on its own say-so: facts from conversation
come from extraction (a later slice), checked by code (ADR 0003).
"""

import os
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated, Any, Literal, TypeVar

from fastapi import APIRouter, FastAPI, Path, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

import sahachar
from sahachar.case import Case, DocumentRegion, Fact, Quote, Turn, UngroundedFact, render
from sahachar_store import CaseNotFound, CaseStore, StaleCase, connect
from sahachar_store.codec import encode_value

CASE_ID = r"^case-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
FACT_NAME = r"^[a-z][a-z0-9_]{0,63}$"
ATTEMPTS = 3
"""How many times a change is tried on a freshly loaded case when another writer got in
first (defaults-taken 20)."""

CaseId = Annotated[str, Path(pattern=CASE_ID, description="The case's id")]
FactName = Annotated[str, Path(pattern=FACT_NAME, description="The fact's name")]
T = TypeVar("T")


# --- what goes in ---------------------------------------------------------------------------


def _not_blank(text: str) -> str:
    if not text.strip():
        raise ValueError("must not be blank")
    return text


class TurnIn(BaseModel):
    author: Literal["person", "helper"] = Field(
        description="The person, or someone assisting them. The assistant's and staff's "
        "turns are not added through this route."
    )
    text: str = Field(min_length=1, max_length=4000)

    _text = field_validator("text")(_not_blank)


class CorrectionIn(BaseModel):
    name: str = Field(pattern=FACT_NAME)
    value: str = Field(min_length=1, max_length=500, description="The value, in the person's words")

    _value = field_validator("value")(_not_blank)


# --- what comes out -------------------------------------------------------------------------


class TypedValue(BaseModel):
    type: Literal["str", "int", "bool", "date", "decimal"]
    value: str | int | bool


class QuoteOut(BaseModel):
    type: Literal["quote"] = "quote"
    turn_id: str
    start: int
    end: int
    text: str


class DocumentRegionOut(BaseModel):
    type: Literal["document_region"] = "document_region"
    document_id: str
    page: int
    box: tuple[float, float, float, float]


class FactOut(BaseModel):
    id: str
    name: str
    value: TypedValue
    display: str
    evidence: list[QuoteOut | DocumentRegionOut]
    recorded_at: datetime
    supersedes: str | None


class TurnOut(BaseModel):
    id: str
    author: str
    text: str
    at: datetime


class CaseOut(BaseModel):
    id: str
    opened_at: datetime | None
    turn_count: int
    facts: list[FactOut] = Field(description="The fact in force for each name")


class SummaryOut(BaseModel):
    lines: list[str] = Field(description='"What I have so far", one line per current fact')


class FactViewOut(BaseModel):
    value: TypedValue
    said: str | None
    source: str


class ViewOut(BaseModel):
    facts: dict[str, FactViewOut]
    turns: list[TurnOut]
    turn_count: int


class HistoryOut(BaseModel):
    facts: list[FactOut] = Field(description="Every value the fact has had, oldest first")


class Health(BaseModel):
    status: str
    version: str


# --- the application ------------------------------------------------------------------------


def create_app(
    store: CaseStore | None = None, clock: Callable[[], datetime] | None = None
) -> FastAPI:
    """The application. Without a store, it uses the database in SAHACHAR_DATABASE_URL;
    without a clock, the system's. Every request reads the clock at most once."""
    if store is None:
        url = os.environ.get("SAHACHAR_DATABASE_URL", "")
        if not url:
            raise RuntimeError("SAHACHAR_DATABASE_URL is not set")
        store = CaseStore(connect(url))
    cases = store
    now = clock or (lambda: datetime.now(UTC))

    app = FastAPI(
        title="Sahachar",
        version=sahachar.__version__,
        openapi_url="/v1/openapi.json",
        docs_url="/v1/docs",
        redoc_url=None,
    )
    _add_problem_handlers(app)
    v1 = APIRouter(prefix="/v1")

    def change(case_id: str, apply: Callable[[Case], T]) -> T:
        """Load the case, apply the change, save it; if another writer got in first, do it
        again on the fresh case."""
        for _ in range(ATTEMPTS):
            case = cases.load(case_id)
            result = apply(case)
            try:
                cases.save(case)
            except StaleCase:
                continue
            return result
        raise StaleCase(f"case {case_id!r} kept changing; try again")

    @v1.get("/health", response_model=Health, tags=["operations"])
    def health() -> Health:
        return Health(status="ok", version=sahachar.__version__)

    @v1.post("/cases", response_model=CaseOut, status_code=201, tags=["cases"])
    def open_case() -> CaseOut:
        case = Case.open(f"case-{uuid.uuid4()}", now())
        cases.save(case)
        return _case_out(case)

    @v1.get("/cases/{case_id}", response_model=CaseOut, tags=["cases"])
    def read_case(case_id: CaseId) -> CaseOut:
        return _case_out(cases.load(case_id))

    @v1.post("/cases/{case_id}/turns", response_model=TurnOut, status_code=201, tags=["cases"])
    def add_turn(case_id: CaseId, turn: TurnIn) -> TurnOut:
        at = now()
        added = change(case_id, lambda case: case.add_turn(turn.author, turn.text, at))
        return _turn_out(added)

    @v1.post(
        "/cases/{case_id}/corrections", response_model=FactOut, status_code=201, tags=["cases"]
    )
    def correct(case_id: CaseId, correction: CorrectionIn) -> FactOut:
        """The person corrects a fact directly, from "what I have so far". Their words are
        added as a turn, and the fact is recorded on that turn: a new value supersedes the
        old one, the same value corroborates it."""
        at = now()

        def apply(case: Case) -> tuple[Case, Fact]:
            turn = case.add_turn("person", correction.value, at)
            quote = Quote(turn.id, 0, len(turn.text))
            return case, case.record(correction.name, correction.value.strip(), quote, at)

        case, fact = change(case_id, apply)
        return _fact_out(case, fact)

    @v1.get("/cases/{case_id}/summary", response_model=SummaryOut, tags=["cases"])
    def summary(case_id: CaseId) -> SummaryOut:
        return SummaryOut(lines=cases.load(case_id).summary())

    @v1.get("/cases/{case_id}/view", response_model=ViewOut, tags=["cases"])
    def view(case_id: CaseId, last_turns: Annotated[int, Query(ge=0, le=50)] = 6) -> ViewOut:
        """What a model call sees: the current facts and the last few turns. Its size does
        not grow with the conversation."""
        seen = cases.load(case_id).view(last_turns=last_turns)
        return ViewOut(
            facts={
                name: FactViewOut(
                    value=TypedValue(**encode_value(fact.value)), said=fact.said, source=fact.source
                )
                for name, fact in seen.facts.items()
            },
            turns=[_turn_out(turn) for turn in seen.turns],
            turn_count=seen.turn_count,
        )

    @v1.get("/cases/{case_id}/facts/{name}/history", response_model=HistoryOut, tags=["cases"])
    def history(case_id: CaseId, name: FactName) -> HistoryOut:
        case = cases.load(case_id)
        return HistoryOut(facts=[_fact_out(case, fact) for fact in case.history(name)])

    app.include_router(v1)
    return app


# --- shaping responses ----------------------------------------------------------------------


def _case_out(case: Case) -> CaseOut:
    return CaseOut(
        id=case.id,
        opened_at=case.opened_at,
        turn_count=len(case.turns),
        facts=[_fact_out(case, fact) for fact in case.current().values()],
    )


def _turn_out(turn: Turn) -> TurnOut:
    return TurnOut(id=turn.id, author=turn.author, text=turn.text, at=turn.at)


def _fact_out(case: Case, fact: Fact) -> FactOut:
    evidence: list[QuoteOut | DocumentRegionOut] = []
    for item in fact.evidence:
        if isinstance(item, DocumentRegion):
            evidence.append(
                DocumentRegionOut(document_id=item.document_id, page=item.page, box=item.box)
            )
        else:
            evidence.append(
                QuoteOut(
                    turn_id=item.turn_id,
                    start=item.start,
                    end=item.end,
                    text=case.quoted_text(item) or "",
                )
            )
    return FactOut(
        id=fact.id,
        name=fact.name,
        value=TypedValue(**encode_value(fact.value)),
        display=render(fact.value),
        evidence=evidence,
        recorded_at=fact.recorded_at,
        supersedes=fact.supersedes,
    )


# --- problems (RFC 9457) --------------------------------------------------------------------


def _problem(status: int, title: str, detail: str) -> JSONResponse:
    body: dict[str, Any] = {
        "type": "about:blank",
        "title": title,
        "status": status,
        "detail": detail,
    }
    return JSONResponse(body, status_code=status, media_type="application/problem+json")


def _add_problem_handlers(app: FastAPI) -> None:
    async def not_found(request: Request, error: Exception) -> JSONResponse:
        return _problem(404, "No such case", "There is no case with this id.")

    async def stale(request: Request, error: Exception) -> JSONResponse:
        return _problem(409, "The case kept changing", "Load the case again and retry.")

    async def ungrounded(request: Request, error: Exception) -> JSONResponse:
        return _problem(422, "Not grounded", str(error))

    app.add_exception_handler(CaseNotFound, not_found)
    app.add_exception_handler(StaleCase, stale)
    app.add_exception_handler(UngroundedFact, ungrounded)
