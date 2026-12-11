"""The case record in Postgres: an append-only log of events, loaded by replaying them
through the engine (ADR 0002, ADR 0007). Needs the sandbox's database (`./mk up`)."""

import os
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
import sqlalchemy as sa

from sahachar.case import Case, DocumentRegion, Quote
from sahachar_store import CaseNotFound, CaseStore, StaleCase, connect, migrate

T0 = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


def at(minutes: int) -> datetime:
    return T0 + timedelta(minutes=minutes)


def quote(turn, words: str) -> Quote:
    start = turn.text.index(words)
    return Quote(turn_id=turn.id, start=start, end=start + len(words))


@pytest.fixture(scope="module")
def engine():
    url = os.environ.get("SAHACHAR_DATABASE_URL", "")
    assert url, "SAHACHAR_DATABASE_URL is not set; start the sandbox with ./mk up"
    engine = connect(url)
    migrate(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def store(engine):
    return CaseStore(engine)


def new_id() -> str:
    return f"case-{uuid.uuid4()}"


def a_case(case_id: str) -> Case:
    case = Case(case_id)
    first = case.add_turn("person", "It was on Monday, about 4,500 rupees.", at(0))
    case.record("event_day", "Monday", quote(first, "Monday"), at(0))
    case.record("amount", Decimal("4500.50"), quote(first, "4,500 rupees"), at(0))
    case.add_turn("assistant", "Thank you.", at(1))
    fix = case.add_turn("person", "Tuesday, sorry. And yes, 4,500 rupees.", at(2))
    case.record("event_day", "Tuesday", quote(fix, "Tuesday"), at(2))
    case.record("amount", Decimal("4500.50"), quote(fix, "4,500 rupees"), at(2))
    case.record("start_date", date(2026, 4, 1), DocumentRegion("doc-7", 2, (1.5, 2, 3, 4)), at(3))
    helper = case.add_turn("helper", "Someone was hurt; he is 64.", at(4))
    case.record("someone_hurt", True, quote(helper, "Someone was hurt"), at(4))
    case.record("age", 64, quote(helper, "64"), at(4))
    return case


def test_a_saved_case_loads_back_the_same(store):
    case_id = new_id()
    original = a_case(case_id)

    store.save(original)
    loaded = store.load(case_id)

    assert loaded.turns == original.turns
    assert loaded.facts == original.facts
    assert loaded.summary() == original.summary()
    assert [f.value for f in loaded.history("event_day")] == ["Monday", "Tuesday"]
    assert type(loaded.current()["amount"].value) is Decimal
    assert type(loaded.current()["age"].value) is int
    assert type(loaded.current()["someone_hurt"].value) is bool
    assert type(loaded.current()["start_date"].value) is date


def test_saving_again_appends_only_what_is_new(store, engine):
    case_id = new_id()
    case = a_case(case_id)
    store.save(case)
    store.save(case)  # nothing new: nothing written

    turn = case.add_turn("person", "Also, the reference is R-17.", at(9))
    case.record("reference", "R-17", quote(turn, "R-17"), at(9))
    store.save(case)

    with engine.connect() as conn:
        count = conn.execute(
            sa.text("SELECT count(*) FROM sahachar.case_events WHERE case_id = :id"),
            {"id": case_id},
        ).scalar_one()
    assert count == len(case.events)
    assert store.load(case_id).current()["reference"].value == "R-17"


def test_a_case_that_was_never_saved_is_not_found(store):
    with pytest.raises(CaseNotFound):
        store.load(new_id())


def test_two_writers_on_one_case_cannot_both_append(store):
    case_id = new_id()
    store.save(a_case(case_id))
    first, second = store.load(case_id), store.load(case_id)
    first.add_turn("person", "From one device.", at(10))
    second.add_turn("person", "From another device.", at(10))

    store.save(first)
    with pytest.raises(StaleCase):
        store.save(second)

    assert store.load(case_id).turns[-1].text == "From one device."


def test_the_log_cannot_be_changed_or_deleted(store, engine):
    case_id = new_id()
    store.save(a_case(case_id))

    for statement in (
        "UPDATE sahachar.case_events SET payload = '{}' WHERE case_id = :id",
        "DELETE FROM sahachar.case_events WHERE case_id = :id",
    ):
        with pytest.raises(sa.exc.DBAPIError, match="append-only"), engine.begin() as conn:
            conn.execute(sa.text(statement), {"id": case_id})

    assert store.load(case_id).facts == a_case(case_id).facts


def test_a_long_case_loads_back_intact(store):
    case_id = new_id()
    case = Case(case_id)
    for i in range(300):
        turn = case.add_turn("person", f"The reference is R{i % 7}.", at(i))
        case.record("reference", f"R{i % 7}", quote(turn, f"R{i % 7}"), at(i))
        if i % 50 == 49:
            store.save(case)
    store.save(case)

    loaded = store.load(case_id)

    assert len(loaded.turns) == 300
    assert loaded.current()["reference"].value == "R5"  # 299 % 7
    assert loaded.facts == case.facts


def test_migrating_twice_changes_nothing(engine):
    migrate(engine)
    migrate(engine)


def test_an_opened_case_with_nothing_else_is_stored_and_found(store):
    case_id = new_id()
    store.save(Case.open(case_id, at(0)))

    loaded = store.load(case_id)

    assert loaded.opened_at == at(0)
    assert loaded.turns == ()
