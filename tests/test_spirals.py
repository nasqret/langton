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
            if d.get("picture"): continue      # shown as a picture, not walked in the page
            self.assertGreaterEqual(len(d["begins"]), d["offset"] + 60 * d["laps"] + 1)
            self.assertEqual(sorted(d["begins"]), d["begins"])
            self.assertTrue(all(s["link"].startswith("https://github.com/") for s in d["starts"]))

    def test_growth(self):
        said = subprocess.run([sys.executable, "-B", HERE / "spiral.py", "741", "1580", "1592"], capture_output=True, text=True, check=True).stdout
        self.assertEqual(said.count("PROVED. The ant never builds a highway."), 3, said)
        self.assertNotIn("NOT PROVED", said)

    def test_no_borrowed_classes(self):
        """The page loads site.css too: a class with a rule there changes the page unless it is meant to (31 December 2026: `.key` made a paragraph one word wide)."""
        import re
        root = HERE.parent; css = re.sub(r'/\*.*?\*/', '', (root / 'site.css').read_text(), flags=re.S)
        used = {c for f in ('index.html', 'spirals.js') for m in re.findall(r'class="([^"$]*)"', (root / 'spirals' / f).read_text()) for c in m.split()}
        shared = {c for c in used if re.search(r'\.' + re.escape(c) + r'(?![\w-])', css)}
        self.assertLessEqual(shared, {'top', 'brand', 'go', 'deck', 'row', 'close', 'foot'})

if __name__ == "__main__":
    unittest.main()
