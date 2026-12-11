"""Project-wide rules that code can check: the licence, the decisions, and the engine's
neutrality towards any one domain (ADR 0006)."""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "packages" / "sahachar"
# Every package's source: the engine, the server and whatever comes next. Domain plugins
# live in plugins/ and are not scanned.
SOURCES = ROOT / "packages"

# Words that would tie the engine to one domain or one country's institutions. A domain
# plugin may use them; the engine may not.
DOMAIN_WORDS = re.compile(
    r"\b(insur\w*|insurer|policyholder|bank\w*|nbfc|loan\w*|pension\w*|irdai|rbi|sebi"
    r"|vahan|digilocker|cpgrams|ombudsman)\b",
    re.IGNORECASE,
)


def test_the_licence_is_apache_2():
    assert "Apache License" in (ROOT / "LICENSE").read_text()
    assert "Version 2.0, January 2004" in (ROOT / "LICENSE").read_text()


def test_every_decision_states_its_status():
    adrs = sorted((ROOT / "docs" / "adr").glob("[0-9][0-9][0-9][0-9]-*.md"))
    assert adrs, "no ADRs found"
    for adr in adrs:
        assert re.search(r"^Status: (Proposed|Accepted|Superseded)", adr.read_text(), re.M), (
            f"{adr.name} has no Status line"
        )


def test_no_package_names_a_domain():
    sources = [path for path in SOURCES.glob("*/src/**/*.py")]
    assert sources, "no package has source files"
    found = [
        f"{path.relative_to(ROOT)}:{number}: {match.group(0)}"
        for path in sources
        for number, line in enumerate(path.read_text().splitlines(), start=1)
        for match in DOMAIN_WORDS.finditer(line)
    ]
    assert not found, "the engine names a domain:\n" + "\n".join(found)


def test_the_engine_depends_on_nothing():
    """The engine is plain Python (ADR 0007): the server, the store and the adapters depend
    on it, never the reverse."""
    project = tomllib.loads((ENGINE / "pyproject.toml").read_text())["project"]

    assert project["dependencies"] == []
