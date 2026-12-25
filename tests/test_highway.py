"""The checker for highway certificates accepts true ones and refuses false ones."""

import json
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from highway import PERIOD, Ant, check, make  # noqa: E402

EMPTY = {"ant": [0, 0], "heading": 0, "black": []}


def turns(board, n):
    ant = Ant(board)
    return [ant.move() for _ in range(n)]


class Highway(unittest.TestCase):
    def test_empty_board(self):
        cert = make(EMPTY)
        self.assertEqual((cert["T"], cert["shift"]), (9977, [-2, -2]))
        for later in (9977, 9978, 12345):
            self.assertEqual(check(EMPTY | {"T": later, "shift": [-2, -2]}), 9977)
        for T, shift in ((9976, [-2, -2]), (9977, [2, -2]), (9977, [-2, 0]), (9977, [-4, -4])):
            with self.assertRaises(ValueError):
                check(EMPTY | {"T": T, "shift": shift})

    def test_what_repeats(self):
        """On the empty grid the square alone repeats one move earlier than the direction and the colour."""
        ant, poses, colours = Ant(EMPTY), [], []
        for _ in range(9977 + 20 * PERIOD):
            poses.append(ant.pose())
            colours.append(ant.move())

        def first(same):
            t = len(poses) - PERIOD
            while t and same(t - 1, t - 1 + PERIOD):
                t -= 1
            return t

        self.assertEqual(first(lambda i, j: (poses[j][0] - poses[i][0], poses[j][1] - poses[i][1]) == (-2, -2)), 9976)
        self.assertEqual(first(lambda i, j: poses[i][2] == poses[j][2]), 9977)
        self.assertEqual(first(lambda i, j: colours[i] == colours[j]), 9977)

    def test_random_starts(self):
        dice = random.Random(7)
        for _ in range(12):
            squares = {(dice.randint(-4, 4), dice.randint(-4, 4)) for _ in range(dice.randint(1, 12))}
            board = {"ant": [0, 0], "heading": 0, "black": [list(z) for z in sorted(squares)]}
            cert = make(board)
            first = check(cert)
            t = turns(board, first + 150 * PERIOD)
            self.assertTrue(all(t[i] == t[i + PERIOD] for i in range(first, len(t) - PERIOD)))
            self.assertFalse(first and t[first - 1] == t[first - 1 + PERIOD])

    def test_square_far_ahead(self):
        """One black square on the road, 200 laps ahead: the first highway ends there, so its certificate is refused."""
        ant = Ant(EMPTY)
        for _ in range(9977 + 200 * PERIOD):
            ant.move()
        # the first square of this lap that no earlier move has visited
        seen, walk = set(), Ant(EMPTY)
        for _ in range(9977 + 200 * PERIOD):
            seen.add((walk.x, walk.y))
            walk.move()
        while (ant.x, ant.y) in seen:
            ant.move()
        board = EMPTY | {"black": [[ant.x, ant.y]]}
        with self.assertRaises(ValueError):
            check(board | {"T": 9977, "shift": [-2, -2]})
        self.assertGreater(check(make(board)), 9977 + 200 * PERIOD)

    def test_never(self):
        """No T works for the smallest start without a highway."""
        twelve = [[-2, 1], [1, 9], [1, 11], [2, -11], [2, -3], [2, 0], [2, 11], [3, -10], [4, 10], [9, -2], [9, 4], [11, -1]]
        with self.assertRaises(ValueError):
            make(EMPTY | {"black": twelve}, 200_000)


if __name__ == "__main__":
    unittest.main()
