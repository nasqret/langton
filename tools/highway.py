"""Check that Langton's ant ends on the highway, from a start, a step T and a shift.

    python3 tools/highway.py check FILE...      prove every certificate, print the first step of the highway
    python3 tools/highway.py make  FILE...      find T and shift for a start and print the certificate

A certificate is a start in the usual form and two numbers more:

    {"ant": [0, 0], "heading": 0, "black": [[2, 0], [-2, 1]], "T": 10000, "shift": [-2, 2]}

x grows to the east, y to the north, heading 0 is north, 1 east, 2 south, 3 west. T is the number of moves
already made. It may be later than the first step of the highway. The shift is the way that the ant goes
in 104 moves.

The first step is the least T from which three things repeat: the square (one shift further), the direction in
which the ant arrives, and the colour that it finds. The square alone repeats one move earlier. So some programs
say 9976 for the empty grid where this one says 9977.

Why a finite check is enough. Call the 104 moves after step T + 104 m lap m, and R the squares that lap 0
visits, so lap m visits R + m * shift if all laps have the same turns. The check runs laps until two
things are true:

  1. the last J laps had the turns of lap 0, where R and R + j * shift have no common square for j > J;
  2. every square of lap m has passed the box around all squares that were black at step T, in the
     direction of the shift along at least one axis. Then the same is true for all later laps.

A square that the next lap reads was either visited by one of the last J laps, and then it has the colour
that the lap before found one shift behind. Or no lap has visited it, and then it is white, just as it was
one shift behind. So the next lap has the same turns, and so on for ever.
"""

import json
import sys

STEP = [(0, 1), (1, 0), (0, -1), (-1, 0)]
PERIOD = 104


class Ant:
    def __init__(self, board):
        (self.x, self.y), self.d = board["ant"], board["heading"]
        self.black = {(x, y) for x, y in board["black"]}

    def move(self):
        """One move. Returns the turn: True for right, on a white square."""
        here = (self.x, self.y)
        white = here not in self.black
        self.d = (self.d + (1 if white else -1)) % 4
        self.black ^= {here}
        self.x += STEP[self.d][0]
        self.y += STEP[self.d][1]
        return white

    def pose(self):
        return self.x, self.y, self.d

    def lap(self):
        """104 moves: the turns, and the squares they start from."""
        turns, squares = [], []
        for _ in range(PERIOD):
            squares.append((self.x, self.y))
            turns.append(self.move())
        return turns, squares


def check(cert, longest=5_000_000):
    """Raises ValueError if the certificate is wrong. Returns the first step of the highway."""
    T, (sx, sy) = cert["T"], cert["shift"]
    if not 0 <= T <= longest:
        raise ValueError(f"T must be between 0 and {longest}")
    if abs(sx) != 2 or abs(sy) != 2:
        raise ValueError("the highway goes two squares along both axes in 104 moves")
    ant, before = Ant(cert), []
    for _ in range(T):
        before.append(ant.move())
    black = ant.black or {(ant.x, ant.y)}
    left, right = min(x for x, _ in black), max(x for x, _ in black)
    low, high = min(y for _, y in black), max(y for _, y in black)
    start = ant.pose()
    turns, squares = ant.lap()
    region = set(squares)
    J = max(j for j in range(PERIOD) if region & {(x + j * sx, y + j * sy) for x, y in region})
    m = 0
    while True:
        want = (start[0] + (m + 1) * sx, start[1] + (m + 1) * sy, start[2])
        if ant.pose() != want:
            raise ValueError(f"after step {T + PERIOD * (m + 1)} the ant is not one shift further")
        past = all((x + m * sx > right if sx > 0 else x + m * sx < left) or (y + m * sy > high if sy > 0 else y + m * sy < low)
                   for x, y in region)
        if past and m > J:
            break
        m += 1
        if m > 10 * longest // PERIOD:
            raise ValueError("the box of black squares is too large")
        if ant.lap()[0] != turns:
            raise ValueError(f"lap {m} has other turns")
    # the first step of the highway: go back from T while the turns fit the period
    word, first = turns, T
    while first and before[first - 1] == word[(first - 1 - T) % PERIOD]:
        first -= 1
    return first


def make(board, longest=5_000_000):
    """Finds T and shift, the first ones that check() accepts."""
    ant, turns, poses, same = Ant(board), [], [], 0
    while len(turns) < longest:
        poses.append(ant.pose())
        turns.append(ant.move())
        same = same + 1 if len(turns) > PERIOD and turns[-1] == turns[-1 - PERIOD] else 0
        if same == 12 * PERIOD:
            T = len(turns) - same - PERIOD
            a, b = poses[T], poses[T + PERIOD]
            cert = {"ant": board["ant"], "heading": board["heading"], "black": board["black"], "T": T, "shift": [b[0] - a[0], b[1] - a[1]]}
            try:
                check(cert, longest)
                return cert
            except ValueError:
                pass            # a black square further on ends this highway, go on
    raise ValueError(f"no highway in {longest} steps")


def main(args):
    if len(args) < 2 or args[0] not in ("check", "make"):
        sys.exit(__doc__)
    bad = 0
    for name in args[1:]:
        with open(name) as f:
            board = json.load(f)
        try:
            if args[0] == "make":
                print(json.dumps(make(board)))
            else:
                first = check(board)
                print(f"{name}: proved. {len(board['black'])} black squares, the highway begins at step {first} and goes {board['shift']} in 104 steps")
        except (ValueError, KeyError, TypeError) as why:
            bad += 1
            print(f"{name}: not proved, {why}")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main(sys.argv[1:])
