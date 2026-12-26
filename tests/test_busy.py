"""The table of the busy ant: every start is run again, and no final number is smaller than a known start."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import highway  # noqa: E402

DATA = json.loads((ROOT / "data/busy.json").read_text())
PEOPLE = {p["id"]: p for p in json.loads((ROOT / "data/people.json").read_text())["people"]}


def far(start):
    return max(max(abs(x), abs(y)) for x, y in start["black"])


class Busy(unittest.TestCase):
    def test_every_start(self):
        for s in DATA["starts"]:
            with self.subTest(s["black"]):
                self.assertEqual(len({tuple(z) for z in s["black"]}), len(s["black"]))
                self.assertIn(s["by"], PEOPLE)
                self.assertRegex(s["when"], r"^2026-12-\d\d$|^20\d\d-\d\d-\d\d$")
                self.assertTrue(s["source"].startswith("https://"))
                self.assertEqual(highway.check(highway.make({"ant": [0, 0], "heading": 0, "black": s["black"]})), s["steps"])

    def test_places(self):
        final = [(n, r) for x in DATA["exact"] for n in x["n"] for r in x["R"]]
        self.assertEqual(len(set(final)), len(final))
        for x in DATA["exact"]:
            self.assertIn(x["by"], PEOPLE)
            self.assertTrue(x["how"] and x["source"].startswith("https://"))
        for x in DATA["counting"]:
            self.assertIn(x["by"], PEOPLE)
            self.assertNotIn((x["n"], x["R"]), final)
        for n, r in final:
            self.assertIn(r, DATA["columns"])
            self.assertIn(n, range(1, DATA["rows"] + 1))
        for n in range(1, DATA["rows"] + 1):
            self.assertTrue(any(len(s["black"]) <= n and far(s) <= DATA["columns"][0] for s in DATA["starts"]))

    def test_table(self):
        table, asked = build.busy(PEOPLE)
        self.assertEqual(table.count("data-slow="), DATA["rows"] * len(DATA["columns"]))
        self.assertEqual(asked, DATA["asked"])


if __name__ == "__main__":
    unittest.main()
