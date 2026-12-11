"""The case record: the memory of one case (ADR 0002).

A case holds the turns of the conversation and the facts drawn from them. A fact is kept
only if its evidence is a verbatim span of what the person (or someone assisting them)
said, or a region of a document. The record is append-only: a correction supersedes a
fact, a repetition corroborates it, and nothing is ever removed.

Every model call works from `Case.view()`, a compact view built fresh from the record,
never from the growing transcript.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Literal, get_args

Author = Literal["person", "helper", "assistant", "staff"]
"""Who wrote a turn: the person the case is about, someone assisting them (a relative, a
correspondent, an operator), the assistant, or a member of the deploying organisation's
staff."""

GROUNDING_AUTHORS: frozenset[Author] = frozenset({"person", "helper"})
"""Whose words can ground a fact. Never the assistant's: a model cannot make something a
fact by saying it."""

Value = str | int | bool | date | Decimal


class UngroundedFact(ValueError):
    """The evidence offered for a fact does not hold."""


@dataclass(frozen=True)
class Turn:
    id: str
    author: Author
    text: str
    at: datetime


@dataclass(frozen=True)
class Quote:
    """A verbatim span, `text[start:end]`, of one turn."""

    turn_id: str
    start: int
    end: int


@dataclass(frozen=True)
class DocumentRegion:
    """A region of one page of a document, in the page's own coordinates."""

    document_id: str
    page: int
    box: tuple[float, float, float, float]


Evidence = Quote | DocumentRegion


@dataclass(frozen=True)
class Fact:
    id: str
    name: str
    value: Value
    evidence: tuple[Evidence, ...]
    recorded_at: datetime
    supersedes: str | None = None
    """The id of the fact this one corrected, if any."""


@dataclass(frozen=True)
class FactView:
    value: Value
    said: str | None
    """The person's own words for the value, from its latest quote; None if it came from a
    document."""
    source: str


@dataclass(frozen=True)
class CaseView:
    """What a model call sees: the current facts and the last few turns. Its size depends
    on the number of facts and `last_turns`, never on the length of the conversation."""

    case_id: str
    facts: Mapping[str, FactView]
    turns: tuple[Turn, ...]
    turn_count: int


@dataclass(frozen=True)
class CaseOpened:
    """The case was opened. Always the first event, and only once."""

    at: datetime


@dataclass(frozen=True)
class TurnAdded:
    """A turn was added to the case."""

    author: Author
    text: str
    at: datetime


@dataclass(frozen=True)
class FactRecorded:
    """A value was recorded for a fact, on evidence: a new fact, a correction or a
    corroboration, as `Case.record` decided."""

    name: str
    value: Value
    evidence: Evidence
    at: datetime


Event = CaseOpened | TurnAdded | FactRecorded
"""Every accepted change to a case. The log of events is what storage keeps; replaying it
rebuilds the case, re-checking every fact against its evidence."""


class Case:
    def __init__(self, case_id: str) -> None:
        if not case_id.strip():
            raise ValueError("a case needs an id")
        self.id = case_id
        self._turns: list[Turn] = []
        self._turns_by_id: dict[str, Turn] = {}
        self._facts: list[Fact] = []
        self._events: list[Event] = []
        self.committed = 0
        """How many of the events are already stored."""
        self.opened_at: datetime | None = None

    @classmethod
    def open(cls, case_id: str, at: datetime) -> Case:
        """A new case, opened at `at`. Its first event says so, so even an empty case can
        be stored and found."""
        case = cls(case_id)
        case._open(at)
        return case

    @classmethod
    def replay(cls, case_id: str, events: Iterable[Event]) -> Case:
        """Rebuild a case from its events, through the same checks as when they happened.
        Raises `UngroundedFact` if the log does not hold, and `ValueError` if it is out of
        order."""
        case = cls(case_id)
        for event in events:
            if isinstance(event, CaseOpened):
                case._open(event.at)
            elif isinstance(event, TurnAdded):
                case.add_turn(event.author, event.text, event.at)
            else:
                case.record(event.name, event.value, event.evidence, event.at)
        case.mark_committed()
        return case

    def _open(self, at: datetime) -> None:
        if self._events:
            raise ValueError("a case is opened only once, before anything else")
        _require_aware(at)
        self.opened_at = at
        self._events.append(CaseOpened(at=at))

    # --- the event log ------------------------------------------------------------------

    @property
    def events(self) -> tuple[Event, ...]:
        return tuple(self._events)

    def uncommitted(self) -> tuple[Event, ...]:
        """The events not yet stored, in order."""
        return tuple(self._events[self.committed :])

    def mark_committed(self) -> None:
        """Every event so far is stored. Called by storage after a successful save."""
        self.committed = len(self._events)

    # --- the record ---------------------------------------------------------------------

    @property
    def turns(self) -> tuple[Turn, ...]:
        return tuple(self._turns)

    @property
    def facts(self) -> tuple[Fact, ...]:
        """Every fact ever recorded, superseded ones included, in the order recorded."""
        return tuple(self._facts)

    def add_turn(self, author: Author, text: str, at: datetime) -> Turn:
        if author not in get_args(Author):
            raise ValueError(f"unknown author {author!r}")
        _require_aware(at)
        turn = Turn(id=f"t{len(self._turns) + 1}", author=author, text=text, at=at)
        self._turns.append(turn)
        self._turns_by_id[turn.id] = turn
        self._events.append(TurnAdded(author=author, text=text, at=at))
        return turn

    def record(self, name: str, value: Value, evidence: Evidence, at: datetime) -> Fact:
        """Record that `name` is `value`, on `evidence`.

        The same value as the current fact corroborates it (the evidence is added; no new
        fact). A different value supersedes it. Returns the current fact for `name`."""
        if not name.strip():
            raise ValueError("a fact needs a name")
        if isinstance(value, str) and not value.strip():
            raise ValueError(f"an empty value for {name!r}")
        _require_aware(at)
        self._check(evidence)

        current = self.current().get(name)
        self._events.append(FactRecorded(name=name, value=value, evidence=evidence, at=at))
        if current is not None and _same(current.value, value):
            corroborated = dataclasses.replace(current, evidence=(*current.evidence, evidence))
            self._facts[self._facts.index(current)] = corroborated
            return corroborated

        fact = Fact(
            id=f"f{len(self._facts) + 1}",
            name=name,
            value=value,
            evidence=(evidence,),
            recorded_at=at,
            supersedes=current.id if current is not None else None,
        )
        self._facts.append(fact)
        return fact

    # --- reading it ---------------------------------------------------------------------

    def current(self) -> dict[str, Fact]:
        """The fact in force for each name, in the order the names were first recorded."""
        latest: dict[str, Fact] = {}
        for fact in self._facts:
            latest[fact.name] = fact
        return latest

    def history(self, name: str) -> list[Fact]:
        """Every value `name` has had, oldest first."""
        return [fact for fact in self._facts if fact.name == name]

    def superseded_by(self, fact: Fact) -> Fact | None:
        return next((f for f in self._facts if f.supersedes == fact.id), None)

    def quoted_text(self, evidence: Evidence) -> str | None:
        """The words a quote points to; None for a document region."""
        if isinstance(evidence, DocumentRegion):
            return None
        turn = self._turns_by_id[evidence.turn_id]
        return turn.text[evidence.start : evidence.end]

    def view(self, last_turns: int = 6) -> CaseView:
        if last_turns < 0:
            raise ValueError("last_turns cannot be negative")
        facts = {
            name: FactView(
                value=fact.value,
                said=self.quoted_text(fact.evidence[-1]),
                source=_source(fact.evidence[-1]),
            )
            for name, fact in self.current().items()
        }
        recent = tuple(self._turns[-last_turns:]) if last_turns else ()
        return CaseView(self.id, facts, recent, len(self._turns))

    def summary(self, labels: Mapping[str, str] | None = None) -> list[str]:
        """ "What I have so far": one line per current fact, with where it came from."""
        labels = labels or {}
        lines = []
        for name, fact in self.view(last_turns=0).facts.items():
            origin = f'you said: "{fact.said}"' if fact.said is not None else fact.source
            lines.append(f"{labels.get(name, name)}: {render(fact.value)} ({origin})")
        return lines

    # --- grounding ----------------------------------------------------------------------

    def _check(self, evidence: Evidence) -> None:
        if isinstance(evidence, DocumentRegion):
            if not evidence.document_id.strip() or evidence.page < 1:
                raise UngroundedFact("a document region needs a document and a page from 1")
            return
        turn = self._turns_by_id.get(evidence.turn_id)
        if turn is None:
            raise UngroundedFact(f"no turn {evidence.turn_id!r} in case {self.id!r}")
        if turn.author not in GROUNDING_AUTHORS:
            raise UngroundedFact(f"a {turn.author}'s words cannot ground a fact")
        if not 0 <= evidence.start < evidence.end <= len(turn.text):
            raise UngroundedFact(f"the quote is not a span of turn {turn.id!r}")
        if not turn.text[evidence.start : evidence.end].strip():
            raise UngroundedFact("the quote is blank")


def render(value: Value) -> str:
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _source(evidence: Evidence) -> str:
    if isinstance(evidence, DocumentRegion):
        return f"from document {evidence.document_id}, page {evidence.page}"
    return f"from turn {evidence.turn_id}"


def _same(a: Value, b: Value) -> bool:
    """The same value, ignoring case and spacing in text. `True` is not `1`."""
    if type(a) is not type(b):
        return False
    if isinstance(a, str) and isinstance(b, str):
        return " ".join(a.split()).casefold() == " ".join(b.split()).casefold()
    return a == b


def _require_aware(at: datetime) -> None:
    if at.tzinfo is None or at.utcoffset() is None:
        raise ValueError("times must carry a time zone")
