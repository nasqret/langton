"""The table of the busy ant: every start is run again, and no final number is smaller than a known start."""

import json
import os
import sys
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import highway  # noqa: E402

DATA = json.loads((ROOT / "data/busy.json").read_text())
PEOPLE = {p["id"]: p for p in json.loads((ROOT / "data/people.json").read_text())["people"]}


def far(start):
    return max(max(abs(x), abs(y)) for x, y in start["black"])


def onset(black):
    return highway.check(highway.make({"ant": [0, 0], "heading": 0, "black": black}))


class Busy(unittest.TestCase):
    def test_every_start(self):
        for s in DATA["starts"]:
            with self.subTest(s["black"]):
                self.assertEqual(len({tuple(z) for z in s["black"]}), len(s["black"]))
                self.assertIn(s["by"], PEOPLE)
                self.assertRegex(s["when"], r"^2026-12-\d\d$|^20\d\d-\d\d-\d\d$")
                self.assertTrue(s["source"].startswith("https://"))

        # the walks do not depend on each other: the long ones first, three at a time
        starts = sorted(DATA["starts"], key=lambda s: -s["steps"])
        with ProcessPoolExecutor(min(3, os.cpu_count() or 1)) as pool:
            for s, steps in zip(starts, pool.map(onset, [s["black"] for s in starts], chunksize=1)):
                with self.subTest(s["black"]):
                    self.assertEqual(steps, s["steps"])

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

    def test_whole_squares(self):
        rows = DATA["boxes"]
        self.assertEqual([b["N"] for b in rows], sorted({b["N"] for b in rows}))
        self.assertEqual([b["steps"] for b in rows], sorted({b["steps"] for b in rows}))
        for b in rows:
            self.assertLessEqual(set(b["by"]), set(PEOPLE))
            self.assertTrue(0 < b["squares"] <= b["N"] ** 2 and b["link"])
            for s in DATA["starts"]:                    # no start of the other table that fits into this square takes longer
                xs, ys = zip((0, 0), *s["black"])
                if max(max(xs) - min(xs), max(ys) - min(ys)) < b["N"]:
                    self.assertLessEqual(s["steps"], b["steps"], s["black"])

    def test_table(self):
        table, asked = build.busy(PEOPLE)
        self.assertEqual(table.count("data-slow="), DATA["rows"] * len(DATA["columns"]))
        self.assertEqual(asked, DATA["asked"])


if __name__ == "__main__":
    unittest.main()
