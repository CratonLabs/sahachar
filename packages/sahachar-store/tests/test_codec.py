"""Events to JSON and back, with every value type kept exactly. Needs no database."""

from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from sahachar.case import CaseOpened, DocumentRegion, FactRecorded, Quote, TurnAdded
from sahachar_store.codec import decode, encode

IST = timezone(timedelta(hours=5, minutes=30))


@pytest.mark.parametrize(
    "event",
    [
        CaseOpened(datetime(2026, 12, 1, 8, 59, tzinfo=IST)),
        TurnAdded("person", "It was on Monday — सोमवार को.", datetime(2026, 12, 1, 9, tzinfo=IST)),
        FactRecorded("day", "Monday", Quote("t1", 10, 16), datetime(2026, 12, 1, tzinfo=UTC)),
        FactRecorded("n", 64, Quote("t1", 0, 2), datetime(2026, 12, 1, tzinfo=UTC)),
        FactRecorded("hurt", True, Quote("t1", 0, 2), datetime(2026, 12, 1, tzinfo=UTC)),
        FactRecorded(
            "amount", Decimal("4500.50"), Quote("t1", 0, 2), datetime(2026, 12, 1, tzinfo=UTC)
        ),
        FactRecorded(
            "start",
            date(2026, 4, 1),
            DocumentRegion("doc-7", 2, (1.5, 2.0, 3.0, 4.0)),
            datetime(2026, 12, 1, tzinfo=UTC),
        ),
    ],
)
def test_an_event_survives_the_round_trip_exactly(event):
    kind, payload = encode(event)

    back = decode(kind, payload)

    assert back == event
    assert type(getattr(back, "value", None)) is type(getattr(event, "value", None))
    assert back.at.utcoffset() == event.at.utcoffset()


def test_an_unknown_kind_is_refused():
    with pytest.raises(ValueError):
        decode("something", {})
