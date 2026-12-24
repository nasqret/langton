"""The walk and the exact highway test."""

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from ant import bits, highway, letters, trace, walk  # noqa: E402

START = ((0, 0), 0)


def slow(black, pos, heading, steps):
    """The rule written out a second time, with complex numbers."""
    colour = {complex(*c): 1 for c in black}
    z, d = complex(*pos), [1j, 1, -1j, -1][heading]
    turns = []
    for _ in range(steps):
        if colour.get(z):
            d *= 1j
            colour[z] = 0
            turns.append(1)
        else:
            d *= -1j
            colour[z] = 1
            turns.append(0)
        z += d
    return turns, {(int(c.real), int(c.imag)) for c, v in colour.items() if v}, (int(z.real), int(z.imag))


def periodic_from(turns):
    i = len(turns) - 1
    while i >= 104 and turns[i] == turns[i - 104]:
        i -= 1
    return max(i - 103, 0)


class Walk(unittest.TestCase):
    def test_first_steps(self):
        # By hand: a loop back to (0, 0), now black, a second loop back to
        # (0, 0), white again, then (-1, 0), which is black.
        turns, board, pos, heading = walk([], *START, 12)
        self.assertEqual(letters(turns), "RRRR" "LRRR" "RLRR")
        self.assertEqual(letters(bits("RRLR")), "RRLR")
        turns, board, pos, heading = walk([], *START, 1)
        self.assertEqual((board, pos, heading), ({(0, 0)}, (1, 0), 1))

    def test_against_second_implementation(self):
        rng = random.Random(1)
        for _ in range(25):
            black = {(rng.randint(-9, 9), rng.randint(-9, 9)) for _ in range(rng.randint(0, 40))}
            pos, heading = (rng.randint(-3, 3), rng.randint(-3, 3)), rng.randrange(4)
            turns, board, end, _ = walk(black, pos, heading, 3000)
            self.assertEqual((list(turns), board, end), slow(black, pos, heading, 3000))
            self.assertEqual(trace(turns, pos, heading)[1], end)


class Highway(unittest.TestCase):
    def onset(self, black, steps):
        turns, *state = walk(black, *START, steps)
        return highway(turns, *state)

    def test_empty_grid(self):
        self.assertIsNone(self.onset([], 9_800))
        self.assertEqual(self.onset([], 11_000), 9_977)

    def test_square_far_ahead(self):
        """The turns look settled for 25,000 steps, then the ant meets the square."""
        far = [(-718, -700)]
        turns, *state = walk(far, *START, 40_000)
        self.assertEqual(periodic_from(turns), 9_977)
        self.assertIsNone(highway(turns, *state))
        self.assertEqual(self.onset(far, 70_000), 62_130)

    def test_against_long_runs(self):
        rng = random.Random(2)
        seen = 0
        for _ in range(12):
            black = {(rng.randint(-60, 60), rng.randint(-60, 60)) for _ in range(12)}
            turns, *state = walk(black, *START, 30_000)
            found = highway(turns, *state)
            if found is not None:
                seen += 1
                longer, *_ = walk(black, *START, 60_000)
                self.assertEqual(periodic_from(longer), found)
        self.assertGreater(seen, 5)


if __name__ == "__main__":
    unittest.main()
