"""The twelve walls are rebuilt in every lap, and a wall that needs the wrong parity is not."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import walls


class Walls(unittest.TestCase):
    def test_twelve_walls(self):
        self.assertEqual(len(walls.WALLS), 12)
        for (name, steps, way, wall), rows in zip(walls.WALLS, (2, 1, 4, 3, 1, 1, 1, 1, 1, 1, 1, 1)):
            with self.subTest(name):
                self.assertEqual(walls.check(steps, way, wall), [rows] * walls.LAPS)

    def test_a_wall_with_a_long_period(self):
        self.assertEqual(walls.check(72, "west", [".XXXXXX.....", "............", "X......XXXXX"]), [1] * walls.LAPS)

    def test_wrong_parity(self):
        self.assertEqual(walls.check(40, "west", ["XX..", "..XX"]), [3])


if __name__ == "__main__":
    unittest.main()
