"""Events to JSON and back. Every value keeps its exact type: a Decimal stays a Decimal
(never a float), `True` stays a bool (never 1), a date stays a date, and a time keeps its
offset."""

from collections.abc import Mapping
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sahachar.case import (
    Author,
    CaseOpened,
    DocumentRegion,
    Event,
    Evidence,
    FactRecorded,
    Quote,
    TurnAdded,
    Value,
)

CASE_OPENED = "case_opened"
TURN_ADDED = "turn_added"
FACT_RECORDED = "fact_recorded"


def encode(event: Event) -> tuple[str, dict[str, Any]]:
    """The event's kind and its JSON payload."""
    if isinstance(event, CaseOpened):
        return CASE_OPENED, {"at": event.at.isoformat()}
    if isinstance(event, TurnAdded):
        return TURN_ADDED, {"author": event.author, "text": event.text, "at": event.at.isoformat()}
    return FACT_RECORDED, {
        "name": event.name,
        "value": encode_value(event.value),
        "evidence": encode_evidence(event.evidence),
        "at": event.at.isoformat(),
    }


def decode(kind: str, payload: Mapping[str, Any]) -> Event:
    if kind == CASE_OPENED:
        return CaseOpened(datetime.fromisoformat(payload["at"]))
    if kind == TURN_ADDED:
        author: Author = payload["author"]
        return TurnAdded(author, payload["text"], datetime.fromisoformat(payload["at"]))
    if kind == FACT_RECORDED:
        return FactRecorded(
            name=payload["name"],
            value=decode_value(payload["value"]),
            evidence=decode_evidence(payload["evidence"]),
            at=datetime.fromisoformat(payload["at"]),
        )
    raise ValueError(f"unknown event kind {kind!r}")


def encode_value(value: Value) -> dict[str, Any]:
    # bool before int: a bool is an int to isinstance. date is checked as itself: the
    # engine's Value has no datetime.
    if isinstance(value, bool):
        return {"type": "bool", "value": value}
    if isinstance(value, int):
        return {"type": "int", "value": value}
    if isinstance(value, Decimal):
        return {"type": "decimal", "value": str(value)}
    if isinstance(value, date):
        return {"type": "date", "value": value.isoformat()}
    return {"type": "str", "value": value}


def decode_value(data: Mapping[str, Any]) -> Value:
    kind, raw = data["type"], data["value"]
    if kind == "bool":
        return bool(raw)
    if kind == "int":
        return int(raw)
    if kind == "decimal":
        return Decimal(raw)
    if kind == "date":
        return date.fromisoformat(raw)
    if kind == "str":
        return str(raw)
    raise ValueError(f"unknown value type {kind!r}")


def encode_evidence(evidence: Evidence) -> dict[str, Any]:
    if isinstance(evidence, Quote):
        return {
            "type": "quote",
            "turn_id": evidence.turn_id,
            "start": evidence.start,
            "end": evidence.end,
        }
    return {
        "type": "document_region",
        "document_id": evidence.document_id,
        "page": evidence.page,
        "box": list(evidence.box),
    }


def decode_evidence(data: Mapping[str, Any]) -> Evidence:
    if data["type"] == "quote":
        return Quote(data["turn_id"], int(data["start"]), int(data["end"]))
    if data["type"] == "document_region":
        x0, y0, x1, y1 = (float(v) for v in data["box"])
        return DocumentRegion(data["document_id"], int(data["page"]), (x0, y0, x1, y1))
    raise ValueError(f"unknown evidence type {data['type']!r}")
