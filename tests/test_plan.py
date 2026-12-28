"""The test plan and the tests have to tell the same story."""

import re
from pathlib import Path

HERE = Path(__file__).parent
PLAN = (HERE.parent / "TESTPLAN.md").read_text(encoding="utf-8")
REQUIREMENTS, MATRIX = PLAN.split("## 2. Traceability matrix")


def rows(text: str) -> dict[str, list[str]]:
    """Return the tests named in each row that starts with a requirement."""
    found = re.findall(r"^\| (REQ-\w+-\d+) \|(.*)\|$", text, re.MULTILINE)
    return {name: re.findall(r"`(test_\w+)`", tests) for name, tests in found}


def test_every_requirement_has_a_test():
    assert list(rows(MATRIX)) == list(rows(REQUIREMENTS))
    assert all(rows(MATRIX).values())


def test_every_test_has_a_requirement():
    planned = {name for tests in rows(MATRIX).values() for name in tests}
    written = set()
    for file in HERE.glob("test_*.py"):
        if file.name != "test_plan.py":
            code = file.read_text(encoding="utf-8")
            written.update(re.findall(r"^ *def (test_\w+)", code, re.MULTILINE))

    assert planned == written
