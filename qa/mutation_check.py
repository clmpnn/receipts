"""Do the tests notice a wrong tax? Break the code on purpose and find out.

    python qa/mutation_check.py

Each mutation is one small mistake that a person could make. The script puts it into a
copy of the app and runs the tests of the tax. They have to fail. If they pass, there is
a gap in the tests. This needs no database, and it never touches the real files.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MUTATIONS = [
    ("Take 9% of the total, not 9/109", "/ (100 + rate)", "/ 100"),
    ("Round half a cent to the even cent", "=ROUND_HALF_UP", '="ROUND_HALF_EVEN"'),
    ("Always round down", "=ROUND_HALF_UP", '="ROUND_DOWN"'),
    ("Tax zero-rated receipts too", "if is_zero_rated:", "if False:"),
    ("Accept a negative total", "if amount_cents < 0:", "if False:"),
    ("Start every rate one day late", "if day >= first_day:", "if day > first_day:"),
    ("Forget the 8% of 2023", "    (dt.date(2023, 1, 1), 8),\n", ""),
    ("Accept days before GST", 'raise ValueError("There was', 'return 0 or print("'),
]


def tests_pass(app: Path) -> bool:
    command = [sys.executable, "-m", "pytest", "-qx", "tests/test_gst.py"]
    return subprocess.run(command, cwd=app, capture_output=True).returncode == 0


def main() -> int:
    code = (ROOT / "main.py").read_text(encoding="utf-8")
    survivors = 0
    with tempfile.TemporaryDirectory() as folder:
        app = Path(folder)
        shutil.copytree(ROOT / "tests", app / "tests")
        for name in ("page.html", "pytest.ini"):
            shutil.copy(ROOT / name, app)

        (app / "main.py").write_text(code, encoding="utf-8")
        if not tests_pass(app):
            sys.exit("The tests fail without any mutation. Fix that first.")

        for mistake, right, wrong in MUTATIONS:
            if code.count(right) != 1:
                sys.exit(f"main.py has changed. Update this mutation: {mistake}")
            (app / "main.py").write_text(code.replace(right, wrong), encoding="utf-8")
            survived = tests_pass(app)
            survivors += survived
            print("NOT NOTICED" if survived else "noticed    ", mistake)

    print(f"\n{len(MUTATIONS) - survivors} of {len(MUTATIONS)} mistakes were noticed.")
    return 1 if survivors else 0


if __name__ == "__main__":
    sys.exit(main())
