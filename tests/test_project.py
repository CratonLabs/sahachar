"""Project-wide rules that code can check: the licence, the decisions, and the engine's
neutrality towards any one domain (ADR 0006)."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "packages" / "sahachar" / "src"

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


def test_the_engine_names_no_domain():
    sources = list(ENGINE.rglob("*.py"))
    assert sources, "the engine has no source files"
    found = [
        f"{path.relative_to(ROOT)}:{number}: {match.group(0)}"
        for path in sources
        for number, line in enumerate(path.read_text().splitlines(), start=1)
        for match in DOMAIN_WORDS.finditer(line)
    ]
    assert not found, "the engine names a domain:\n" + "\n".join(found)
