"""Builds the starts from boards.json and lets a plain Langton's ant walk.

    python3 ask.py divide 11        the start for the number 11: direction of the last highway, and so the remainder modulo 3
    python3 ask.py all              numbers 1 to 100

White square: turn right. Black square: turn left. Flip the square, go one step ahead. The ant starts on (0, 0) facing north.
A walk counts as finished only if its last 104 steps repeat the turns of the 104 steps before and lie beyond everything that was visited or
black before the highway began. Then nothing is left that could stop it.
"""
import json
import sys
from collections import deque
from pathlib import Path

PARTS = json.loads((Path(__file__).resolve().parent / "boards.json").read_text())


def move(squares, dx, dy):
    return {(x + dx, y + dy) for x, y in squares}


def divide(number):
    p, word = PARTS["remainder"], format(number, "b")
    digits = (move(p["digit"], 56 * k + int(d) * p["one"][0], 56 * k + int(d) * p["one"][1]) for k, d in enumerate(word))
    return {tuple(p["first"])}.union(move(p["last"], 56 * len(word), 56 * len(word)), *digits)


def walk(start, n):
    """First step of the highway and its shift, or None if nothing is decided after n steps."""
    black, x, y, dx, dy, turns, last = set(start), 0, 0, 0, 1, bytearray(), deque(maxlen=105)
    reach = [max(a * u + b * v for u, v in start) for a, b in ((1, 1), (-1, 1), (1, -1), (-1, -1))]
    far = [list(reach)]                     # how far the ant and the black squares reach in the four diagonal directions, noted every 104 steps
    for t in range(n):
        last.append((x, y))
        for k, s in enumerate((x + y, y - x, x - y, -x - y)):
            if s > reach[k]: reach[k] = s
        if t % 104 == 103: far.append(list(reach))
        if (x, y) in black:
            black.remove((x, y)); turns.append(1); dx, dy = -dy, dx
        else:
            black.add((x, y)); turns.append(0); dx, dy = dy, -dx
        x += dx; y += dy
    i = n - 105
    while i >= 0 and turns[i] == turns[i + 104]:
        i -= 1
    sx, sy = last[-1][0] - last[0][0], last[-1][1] - last[0][1]
    if n - i < 1000 or abs(sx) != abs(sy) or not sx:
        return None
    k = ((1, 1), (-1, 1), (1, -1), (-1, -1)).index((sx // abs(sx), sy // abs(sy)))
    if min(x * (sx // abs(sx)) + y * (sy // abs(sy)) for x, y in list(last)[1:]) <= far[(i + 105) // 104 + 1][k] + 9:
        return None
    return i + 1, (sx, sy)


def divided(number):
    start = divide(number)
    return len(start), walk(start, 60000 + 17000 * number.bit_length())


WAY = {(2, 2): (0, "straight on"), (-2, 2): (1, "left"), (2, -2): (2, "right")}

if __name__ == "__main__":
    what, value = (sys.argv[1:] + ["", ""])[:2]
    if what == "divide" and not value.isdecimal():
        sys.exit("Please type a whole number, 0 or more, behind it, for example:  python3 ask.py divide 11")
    if what == "divide":
        squares, end = divided(int(value))
        print(f"{squares} black squares, highway from step {end[0]}, {WAY[end[1]][1]}: remainder {WAY[end[1]][0]}")
    elif what == "all":
        for number in range(1, 101):
            squares, end = divided(number)
            assert squares == 5 * number.bit_length() + 3 and WAY[end[1]][0] == number % 3, number
        print("numbers 1 to 100: all as claimed")
    else:
        print(__doc__)
