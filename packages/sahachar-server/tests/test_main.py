"""`python -m sahachar_server`: migrate the database, or serve the API."""

import pytest

from sahachar_server.__main__ import main, parse


def test_migrate_brings_the_database_up_to_date():
    assert main(["migrate"]) == 0


def test_serve_listens_on_this_machine_only_by_default():
    """No sign-in exists yet (defaults-taken 21): the API must not be reachable from other
    machines unless an operator says so."""
    options = parse(["serve"])

    assert options.host == "127.0.0.1"
    assert options.port == 8000


def test_an_unknown_command_is_refused():
    with pytest.raises(SystemExit):
        parse(["something"])
