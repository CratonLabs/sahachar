"""The case record as a log of what happened to it: every accepted change is an event,
and replaying the events rebuilds the same case. This is what storage keeps (ADR 0002)."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from sahachar.case import (
    Case,
    CaseOpened,
    DocumentRegion,
    FactRecorded,
    Quote,
    TurnAdded,
    UngroundedFact,
)

T0 = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


def at(minutes: int) -> datetime:
    return T0 + timedelta(minutes=minutes)


def quote(turn, words: str) -> Quote:
    start = turn.text.index(words)
    return Quote(turn_id=turn.id, start=start, end=start + len(words))


def a_case_with_history() -> Case:
    case = Case("case-1")
    first = case.add_turn("person", "It was on Monday, about 4,500 rupees.", at(0))
    case.record("event_day", "Monday", quote(first, "Monday"), at(0))
    case.record("amount", Decimal("4500"), quote(first, "4,500 rupees"), at(0))
    case.add_turn("assistant", "Thank you. Anything else?", at(1))
    fix = case.add_turn("person", "Sorry, Tuesday. I told you 4,500 rupees.", at(2))
    case.record("event_day", "Tuesday", quote(fix, "Tuesday"), at(2))
    case.record("amount", Decimal("4500"), quote(fix, "4,500 rupees"), at(2))
    case.record("start_date", date(2026, 4, 1), DocumentRegion("doc-7", 2, (1, 2, 3, 4)), at(3))
    helper = case.add_turn("helper", "Yes, someone was hurt. He is 64.", at(4))
    case.record("someone_hurt", True, quote(helper, "someone was hurt"), at(4))
    case.record("age", 64, quote(helper, "64"), at(4))
    return case


def test_every_accepted_change_is_an_event_in_order():
    case = Case("case-1")
    turn = case.add_turn("person", "It was on Monday.", at(0))
    case.record("event_day", "Monday", quote(turn, "Monday"), at(0))

    assert case.events == (
        TurnAdded(author="person", text="It was on Monday.", at=at(0)),
        FactRecorded(name="event_day", value="Monday", evidence=quote(turn, "Monday"), at=at(0)),
    )


def test_a_refused_change_leaves_no_event():
    case = Case("case-1")
    reply = case.add_turn("assistant", "On Monday?", at(0))

    with pytest.raises(UngroundedFact):
        case.record("event_day", "Monday", quote(reply, "Monday"), at(0))

    assert len(case.events) == 1


def test_replaying_the_events_rebuilds_the_same_case():
    original = a_case_with_history()

    rebuilt = Case.replay("case-1", original.events)

    assert rebuilt.turns == original.turns
    assert rebuilt.facts == original.facts
    assert rebuilt.current() == original.current()
    assert rebuilt.summary() == original.summary()
    assert rebuilt.events == original.events


def test_a_replayed_case_has_nothing_to_save_until_it_changes():
    rebuilt = Case.replay("case-1", a_case_with_history().events)

    assert rebuilt.uncommitted() == ()
    turn = rebuilt.add_turn("person", "One more thing.", at(9))

    assert rebuilt.uncommitted() == (TurnAdded("person", turn.text, at(9)),)
    assert rebuilt.committed == len(rebuilt.events) - 1


def test_marking_committed_clears_what_is_left_to_save():
    case = a_case_with_history()
    assert len(case.uncommitted()) == len(case.events)

    case.mark_committed()

    assert case.uncommitted() == ()
    assert case.committed == len(case.events)


def test_a_log_whose_quotes_no_longer_hold_is_refused_on_replay():
    """Replay re-checks every fact against its evidence: a log whose turn was changed so
    that a quote no longer points into it cannot load."""
    events = list(a_case_with_history().events)
    events[0] = TurnAdded(author="person", text="No.", at=at(0))

    with pytest.raises(UngroundedFact):
        Case.replay("case-1", events)


# --- opening a case ----------------------------------------------------------------------


def test_opening_a_case_is_its_first_event():
    case = Case.open("case-1", at(0))

    assert case.events == (CaseOpened(at=at(0)),)
    assert case.opened_at == at(0)


def test_an_opened_case_replays_with_its_opening_time():
    case = Case.open("case-1", at(0))
    turn = case.add_turn("person", "It was Monday.", at(1))
    case.record("event_day", "Monday", quote(turn, "Monday"), at(1))

    rebuilt = Case.replay("case-1", case.events)

    assert rebuilt.opened_at == at(0)
    assert rebuilt.facts == case.facts


def test_a_case_is_opened_only_once_and_only_first():
    events = [TurnAdded("person", "Hello.", at(0)), CaseOpened(at(1))]

    with pytest.raises(ValueError):
        Case.replay("case-1", events)
    with pytest.raises(ValueError):
        Case.replay("case-1", [CaseOpened(at(0)), CaseOpened(at(1))])
