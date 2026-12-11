"""The case API (ADR 0002, ADR 0007): open a case, add what the person or their helper
says, let them correct a fact directly, and read the case back, as the person sees it
("what I have so far") and as a model call sees it. Needs the sandbox's database."""

import os
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from sahachar.case import Case
from sahachar_server.app import create_app
from sahachar_store import CaseStore, StaleCase, connect, migrate


class Clock:
    """A clock that moves one minute every time it is read."""

    def __init__(self) -> None:
        self.now = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        self.now += timedelta(minutes=1)
        return self.now


@pytest.fixture(scope="module")
def engine():
    url = os.environ.get("SAHACHAR_DATABASE_URL", "")
    assert url, "SAHACHAR_DATABASE_URL is not set; start the sandbox with ./mk up"
    engine = connect(url)
    migrate(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def client(engine):
    return TestClient(create_app(store=CaseStore(engine), clock=Clock()))


def open_case(client) -> str:
    response = client.post("/v1/cases")
    assert response.status_code == 201
    return response.json()["id"]


# --- opening and reading -----------------------------------------------------------------


def test_a_new_case_is_empty_and_can_be_read_back(client):
    case_id = open_case(client)

    response = client.get(f"/v1/cases/{case_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == case_id
    assert body["turn_count"] == 0
    assert body["facts"] == []
    assert body["opened_at"].startswith("2026-12-01T09:01")


def test_an_unknown_case_is_a_404_problem(client):
    response = client.get("/v1/cases/case-00000000-0000-4000-8000-000000000000")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["status"] == 404


def test_a_malformed_case_id_is_refused(client):
    assert client.get("/v1/cases/not a case").status_code == 422


# --- turns -------------------------------------------------------------------------------


def test_the_persons_words_are_added_as_a_turn(client):
    case_id = open_case(client)

    response = client.post(
        f"/v1/cases/{case_id}/turns", json={"author": "person", "text": "It happened on Monday."}
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": "t1",
        "author": "person",
        "text": "It happened on Monday.",
        "at": "2026-12-01T09:02:00Z",
    }
    assert client.get(f"/v1/cases/{case_id}").json()["turn_count"] == 1


@pytest.mark.parametrize("author", ["assistant", "staff", "someone"])
def test_only_the_person_or_their_helper_can_add_a_turn_here(client, author):
    case_id = open_case(client)

    response = client.post(f"/v1/cases/{case_id}/turns", json={"author": author, "text": "Hi."})

    assert response.status_code == 422


def test_an_empty_turn_is_refused(client):
    case_id = open_case(client)

    response = client.post(f"/v1/cases/{case_id}/turns", json={"author": "person", "text": " "})

    assert response.status_code == 422


# --- correcting a fact directly ----------------------------------------------------------


def test_a_correction_is_the_persons_own_words_and_supersedes_the_fact(client):
    case_id = open_case(client)

    first = client.post(
        f"/v1/cases/{case_id}/corrections", json={"name": "event_day", "value": "Monday"}
    )
    second = client.post(
        f"/v1/cases/{case_id}/corrections", json={"name": "event_day", "value": "Tuesday"}
    )

    assert first.status_code == second.status_code == 201
    fact = second.json()
    assert fact["name"] == "event_day"
    assert fact["value"] == {"type": "str", "value": "Tuesday"}
    assert fact["supersedes"] == first.json()["id"]
    assert fact["evidence"] == [
        {"type": "quote", "turn_id": "t2", "start": 0, "end": 7, "text": "Tuesday"}
    ]

    case = client.get(f"/v1/cases/{case_id}").json()
    assert [f["value"]["value"] for f in case["facts"]] == ["Tuesday"]
    assert case["turn_count"] == 2

    history = client.get(f"/v1/cases/{case_id}/facts/event_day/history").json()
    assert [f["value"]["value"] for f in history["facts"]] == ["Monday", "Tuesday"]


def test_a_fact_name_must_be_a_plain_identifier(client):
    case_id = open_case(client)

    response = client.post(
        f"/v1/cases/{case_id}/corrections", json={"name": "Event Day!", "value": "Monday"}
    )

    assert response.status_code == 422


def test_the_history_of_a_fact_never_recorded_is_empty(client):
    case_id = open_case(client)

    response = client.get(f"/v1/cases/{case_id}/facts/event_day/history")

    assert response.status_code == 200
    assert response.json() == {"facts": []}


# --- what I have so far, and the model's view --------------------------------------------


def test_the_summary_is_what_i_have_so_far(client):
    case_id = open_case(client)
    client.post(f"/v1/cases/{case_id}/corrections", json={"name": "event_day", "value": "Monday"})
    client.post(f"/v1/cases/{case_id}/corrections", json={"name": "place", "value": "old bridge"})

    response = client.get(f"/v1/cases/{case_id}/summary")

    assert response.json() == {
        "lines": [
            'event_day: Monday (you said: "Monday")',
            'place: old bridge (you said: "old bridge")',
        ]
    }


def test_the_view_holds_the_current_facts_and_the_last_turns_only(client):
    case_id = open_case(client)
    for i in range(10):
        client.post(f"/v1/cases/{case_id}/turns", json={"author": "person", "text": f"Turn {i}."})
    client.post(f"/v1/cases/{case_id}/corrections", json={"name": "event_day", "value": "Monday"})

    view = client.get(f"/v1/cases/{case_id}/view", params={"last_turns": 3}).json()

    assert view["turn_count"] == 11
    assert [t["text"] for t in view["turns"]] == ["Turn 8.", "Turn 9.", "Monday"]
    assert view["facts"] == {
        "event_day": {
            "value": {"type": "str", "value": "Monday"},
            "said": "Monday",
            "source": "from turn t11",
        }
    }


@pytest.mark.parametrize("last_turns", [-1, 51])
def test_the_view_size_is_bounded(client, last_turns):
    case_id = open_case(client)

    response = client.get(f"/v1/cases/{case_id}/view", params={"last_turns": last_turns})

    assert response.status_code == 422


# --- storage -----------------------------------------------------------------------------


def test_what_one_server_wrote_another_reads(engine, client):
    case_id = open_case(client)
    client.post(f"/v1/cases/{case_id}/corrections", json={"name": "event_day", "value": "Monday"})

    other = TestClient(create_app(store=CaseStore(engine), clock=Clock()))

    assert other.get(f"/v1/cases/{case_id}/summary").json()["lines"] == [
        'event_day: Monday (you said: "Monday")'
    ]


class OnceStaleStore(CaseStore):
    """A store whose first save of a case already held loses the race to another writer."""

    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.lost = False

    def save(self, case: Case) -> None:
        if case.committed and not self.lost:
            self.lost = True
            raise StaleCase(case.id)
        super().save(case)


def test_a_change_that_loses_a_race_is_redone_on_the_fresh_case(engine):
    store = OnceStaleStore(engine)
    client = TestClient(create_app(store=store, clock=Clock()))
    case_id = open_case(client)

    response = client.post(
        f"/v1/cases/{case_id}/turns", json={"author": "person", "text": "Once only."}
    )

    assert response.status_code == 201
    assert store.lost
    assert [t.text for t in store.load(case_id).turns] == ["Once only."]


def test_every_case_route_is_versioned_and_documented(client):
    paths = client.get("/v1/openapi.json").json()["paths"]

    for path in (
        "/v1/cases",
        "/v1/cases/{case_id}",
        "/v1/cases/{case_id}/turns",
        "/v1/cases/{case_id}/corrections",
        "/v1/cases/{case_id}/summary",
        "/v1/cases/{case_id}/view",
        "/v1/cases/{case_id}/facts/{name}/history",
    ):
        assert path in paths
