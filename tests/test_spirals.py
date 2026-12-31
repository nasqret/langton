"""The gallery of spirals: every list of squares is complete, and the smaller starts are proved to grow for ever. The large ones take a few minutes: python3 site/spirals/spiral.py"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "site/spirals"


class Spirals(unittest.TestCase):
    def test_lists(self):
        data = json.loads((HERE / "spirals.json").read_text())
        for d in data:
            self.assertEqual([s["squares"] for s in d["starts"]], [p["squares"] for p in d["proofs"]])
            self.assertGreaterEqual(len(d["begins"]), d["offset"] + 60 * d["laps"] + 1)
            self.assertEqual(sorted(d["begins"]), d["begins"])
            self.assertTrue(all(s["link"].startswith("https://github.com/") for s in d["starts"]))

    def test_growth(self):
        said = subprocess.run([sys.executable, "-B", HERE / "spiral.py", "741", "1580", "1592"], capture_output=True, text=True, check=True).stdout
        self.assertEqual(said.count("PROVED. The ant never builds a highway."), 3, said)
        self.assertNotIn("NOT PROVED", said)


if __name__ == "__main__":
    unittest.main()
