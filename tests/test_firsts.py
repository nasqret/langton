"""The table with one start for each number of black squares: complete, sourced and proved."""

import json
import re
import sys
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from ant import STEP, highway, walk  # noqa: E402
from fold import check, settles  # noqa: E402

FIRSTS = json.loads((ROOT / "data/firsts.json").read_text())["firsts"]
BOARDS = {b["id"]: b for b in json.loads((ROOT / "data/boards.json").read_text())["boards"]}
PEOPLE = {p["id"] for p in json.loads((ROOT / "data/people.json").read_text())["people"]}


def proved(row):
    facts = check(row, row["certificate"])
    return facts | {"settles": settles(row, row["certificate"])}


def fewest(row):
    """The fewest black squares on the whole walk, before and after the start.

    Ahead, two double laps after the pattern has set in are enough: later ones only insert more copies
    of V, which leave the count as it is, and begin with more squares. The way back is the walk of an
    ordinary ant that starts one square behind and faces the other way. It ends on a highway, which
    gains squares in every period.
    """
    f, (x, y), h = row["facts"], row["ant"], row["heading"]
    turns = walk(row["black"], (x, y), h, f["from"] + 2 * f["lap"] + f["lap_growth"])[0]
    dx, dy = STEP[h]
    behind = (x - dx, y - dy), (h + 2) % 4
    steps = 20000
    while True:
        back, board, pos, heading = walk(row["black"], *behind, steps)
        if highway(back, board, pos, heading) is not None:
            break
        steps *= 2
    low = row["count"]
    for way in (turns, back):
        n = row["count"]
        for left in way:
            n += -1 if left else 1
            low = min(low, n)
    return low


class Firsts(unittest.TestCase):
    def test_one_place_for_every_number(self):
        numbers = [r["count"] for r in FIRSTS]
        self.assertEqual(numbers, list(range(numbers[0], 742)))
        self.assertLessEqual(numbers[0], 12)

    def test_sources(self):
        for r in FIRSTS:
            with self.subTest(r["count"]):
                self.assertIn(r["kind"], ("start", "log", "claim", "ours"))
                self.assertTrue({r["who"], r.get("squares", r["who"]), r.get("also", r)["who"]} <= PEOPLE)
                self.assertRegex(r["time"], r"^2026-12-[123]\dT\d\d:\d\d:\d\dZ$")
                self.assertGreaterEqual(r["time"], FIRSTS[-1]["time"])
                self.assertTrue(re.match(r"https://[a-z.]+/", r["url"]))
                if "also" in r:
                    self.assertGreater(r["also"]["time"], r["time"])

    def test_squares(self):
        for r in FIRSTS:
            with self.subTest(r["count"]):
                black = BOARDS[r["board"]]["black"] if "board" in r else r["black"]
                self.assertEqual(len({tuple(z) for z in black}), r["count"])
                self.assertEqual(len(black), r["count"])
                if r["kind"] == "ours":
                    self.assertEqual(r["needed"], r["count"])

    def test_every_start_is_proved(self):
        rows = [r for r in FIRSTS if "board" not in r]
        with ProcessPoolExecutor() as pool:
            for r, facts in zip(rows, pool.map(proved, rows, chunksize=8)):
                with self.subTest(r["count"]):
                    self.assertEqual(facts, r["facts"])
                    self.assertEqual(facts["black"], r["count"])

    def test_ours_are_the_smallest_boards_of_their_walks(self):
        rows = [r for r in FIRSTS if r["kind"] == "ours"]
        with ProcessPoolExecutor() as pool:
            for r, n in zip(rows, pool.map(fewest, rows, chunksize=8)):
                with self.subTest(r["count"]):
                    self.assertEqual(n, r["count"])
                    self.assertEqual(r["fewest"], n)


if __name__ == "__main__":
    unittest.main()
