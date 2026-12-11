"""The case record is the memory (ADR 0002): facts are grounded in what was said, a
correction supersedes a fact without erasing it, and the record never degrades however
long the conversation runs."""

from datetime import UTC, date, datetime, timedelta

import pytest

from sahachar.case import (
    Case,
    DocumentRegion,
    Quote,
    UngroundedFact,
)

T0 = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


def at(minutes: int) -> datetime:
    return T0 + timedelta(minutes=minutes)


def quote(turn, words: str) -> Quote:
    """Evidence for `words` as they appear in `turn`."""
    start = turn.text.index(words)
    return Quote(turn_id=turn.id, start=start, end=start + len(words))


# --- grounding -------------------------------------------------------------------------


def test_a_fact_grounded_in_the_persons_words_is_kept():
    case = Case("case-1")
    turn = case.add_turn("person", "It happened on Monday near the market.", at(0))

    fact = case.record("event_day", "Monday", quote(turn, "on Monday"), at(0))

    assert case.current()["event_day"] == fact
    assert fact.value == "Monday"
    assert case.quoted_text(fact.evidence[0]) == "on Monday"


def test_a_quote_that_is_not_in_the_turn_is_refused():
    case = Case("case-1")
    turn = case.add_turn("person", "It happened on Monday.", at(0))

    with pytest.raises(UngroundedFact):
        case.record("event_day", "Monday", Quote(turn.id, start=10, end=99), at(0))
    with pytest.raises(UngroundedFact):
        case.record("event_day", "Monday", Quote("t-unknown", start=0, end=2), at(0))
    with pytest.raises(UngroundedFact):
        case.record("event_day", "Monday", Quote(turn.id, start=5, end=5), at(0))
    assert case.current() == {}


def test_the_assistants_own_words_never_ground_a_fact():
    case = Case("case-1")
    reply = case.add_turn("assistant", "So it happened on Monday?", at(0))

    with pytest.raises(UngroundedFact):
        case.record("event_day", "Monday", quote(reply, "on Monday"), at(0))


def test_someone_assisting_the_person_can_ground_a_fact():
    case = Case("case-1")
    turn = case.add_turn("helper", "My father says it was on Monday.", at(0))

    case.record("event_day", "Monday", quote(turn, "on Monday"), at(0))

    assert case.current()["event_day"].value == "Monday"


def test_a_document_region_grounds_a_fact():
    case = Case("case-1")
    region = DocumentRegion(document_id="doc-7", page=2, box=(10.0, 20.0, 200.0, 40.0))

    fact = case.record("start_date", date(2026, 4, 1), region, at(0))

    assert case.current()["start_date"] == fact


def test_a_document_region_must_name_a_document_and_a_page():
    case = Case("case-1")
    with pytest.raises(UngroundedFact):
        case.record("start_date", date(2026, 4, 1), DocumentRegion("", 1, (0, 0, 1, 1)), at(0))
    with pytest.raises(UngroundedFact):
        case.record("start_date", date(2026, 4, 1), DocumentRegion("doc-7", 0, (0, 0, 1, 1)), at(0))


def test_an_empty_value_is_refused():
    case = Case("case-1")
    turn = case.add_turn("person", "It was on Monday.", at(0))
    with pytest.raises(ValueError):
        case.record("event_day", "  ", quote(turn, "Monday"), at(0))


# --- corrections -----------------------------------------------------------------------


def test_a_correction_supersedes_the_fact_and_keeps_its_history():
    case = Case("case-1")
    first = case.add_turn("person", "It happened on Monday.", at(0))
    monday = case.record("event_day", "Monday", quote(first, "Monday"), at(0))
    second = case.add_turn("person", "Sorry, actually it was Tuesday, not Monday.", at(5))

    tuesday = case.record("event_day", "Tuesday", quote(second, "actually it was Tuesday"), at(5))

    assert case.current()["event_day"] == tuesday
    assert tuesday.supersedes == monday.id
    assert case.superseded_by(monday) == tuesday
    assert case.superseded_by(tuesday) is None
    assert [f.value for f in case.history("event_day")] == ["Monday", "Tuesday"]


def test_saying_the_same_thing_again_corroborates_instead_of_duplicating():
    case = Case("case-1")
    first = case.add_turn("person", "It happened on Monday.", at(0))
    fact = case.record("event_day", "Monday", quote(first, "Monday"), at(0))
    again = case.add_turn("person", "I told you, Monday!", at(3))

    same = case.record("event_day", "Monday", quote(again, "Monday"), at(3))

    assert same.id == fact.id
    assert len(case.history("event_day")) == 1
    assert [case.quoted_text(e) for e in same.evidence] == ["Monday", "Monday"]
    assert case.current()["event_day"] == same


def test_going_back_to_an_earlier_value_is_a_new_correction():
    case = Case("case-1")
    turns = [
        case.add_turn("person", text, at(i))
        for i, text in enumerate(
            ["It was Monday.", "No, Tuesday.", "Wait, it was Monday after all."]
        )
    ]
    case.record("event_day", "Monday", quote(turns[0], "Monday"), at(0))
    case.record("event_day", "Tuesday", quote(turns[1], "Tuesday"), at(1))
    case.record("event_day", "Monday", quote(turns[2], "Monday"), at(2))

    assert [f.value for f in case.history("event_day")] == ["Monday", "Tuesday", "Monday"]
    assert case.current()["event_day"].value == "Monday"


def test_nothing_is_ever_removed_from_the_record():
    case = Case("case-1")
    for i, day in enumerate(["Monday", "Tuesday", "Wednesday"]):
        turn = case.add_turn("person", f"It was {day}.", at(i))
        case.record("event_day", day, quote(turn, day), at(i))

    assert len(case.facts) == 3
    assert len(case.turns) == 3


# --- long conversations ----------------------------------------------------------------


def test_a_long_conversation_with_corrections_ends_with_the_last_word_on_each_fact():
    """Three hundred turns, five facts, topic switches, repetitions and corrections: the
    record ends exactly where the person last left each fact."""
    case = Case("case-1")
    names = ["event_day", "place", "amount", "reference", "contact_time"]
    last_said: dict[str, str] = {}
    for i in range(300):
        name = names[(i * 7) % len(names)]
        value = f"value-{name}-{(i * 13) % 4}"
        turn = case.add_turn("person", f"About something else... and {value} it is.", at(i))
        case.add_turn("assistant", "Thank you, noted.", at(i))
        case.record(name, value, quote(turn, value), at(i))
        last_said[name] = value

    assert {name: fact.value for name, fact in case.current().items()} == last_said


def test_the_view_for_a_model_call_does_not_grow_with_the_conversation():
    case = Case("case-1")
    for i in range(500):
        turn = case.add_turn("person", f"The reference is R{i % 3}.", at(i))
        case.record("reference", f"R{i % 3}", quote(turn, f"R{i % 3}"), at(i))

    view = case.view(last_turns=6)

    assert len(view.turns) == 6
    assert [t.text for t in view.turns][-1] == "The reference is R1."
    assert list(view.facts) == ["reference"]
    assert view.facts["reference"].value == "R1"
    assert view.facts["reference"].said == "R1"
    assert view.turn_count == 500


# --- what I have so far ----------------------------------------------------------------


def test_the_summary_shows_each_current_fact_with_the_persons_own_words():
    case = Case("case-1")
    turn = case.add_turn("person", "It happened on Monday near the old bridge.", at(0))
    case.record("event_day", "Monday", quote(turn, "on Monday"), at(0))
    case.record("place", "old bridge", quote(turn, "near the old bridge"), at(0))
    fix = case.add_turn("person", "Actually it was Tuesday.", at(1))
    case.record("event_day", "Tuesday", quote(fix, "it was Tuesday"), at(1))

    lines = case.summary(labels={"event_day": "Day", "place": "Place"})

    assert lines == [
        'Day: Tuesday (you said: "it was Tuesday")',
        'Place: old bridge (you said: "near the old bridge")',
    ]


def test_the_summary_names_a_document_as_its_source():
    case = Case("case-1")
    region = DocumentRegion(document_id="doc-7", page=2, box=(0, 0, 1, 1))
    case.record("start_date", date(2026, 4, 1), region, at(0))

    assert case.summary() == ["start_date: 2026-04-01 (from document doc-7, page 2)"]
