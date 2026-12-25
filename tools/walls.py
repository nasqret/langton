"""Highways along walls: twelve walls that the ant can rebuild lap after lap.

    python3 tools/walls.py

In a growing spiral the ant runs along the wall that it built one lap before, and builds the next one. This program takes a
long straight piece of such a wall, lets the ant run along it and puts it back to the beginning, as a corner would do. It
checks that the turns repeat, and that every lap leaves the same wall, moved outwards.

The ant never changes the parity of x + y + heading. So a lap counts only if it begins with the same parity as the first.
A spiral also needs corners that are rebuilt. Corners that point outwards are known only for the first wall. The last six walls were found by
Aether-254, who also proved in Lean that there are infinitely many.
"""
STEP = [(0, 1), (1, 0), (0, -1), (-1, 0)]    # north, east, south, west
LENGTH, LAPS = 900, 8
# name, steps per period, does the ant go west (wall on its left) or east (wall on its right), rows from the outside in
WALLS = [
    ("all known spirals", 32, "west", ["XX..", "XXXX", "XX.."]),
    ("24 steps", 24, "west", ["XX..", "....", "..XX"]),
    ("48 steps", 48, "west", "XX.. ..XX X..X XX.. XX.. X..X .XX. ..XX ..XX .XX. X..X XX.. XX.. ...X".split()),
    ("one line", 20, "west", ["XX"]),
    ("three lines", 20, "west", ["XX", "XX", "XX"]),
    ("one line, wall on the right", 4, "east", ["XX"]),
    # found by Aether-254, https://github.com/Aether-254/langtonsant/tree/main/research/spiral-walls/forward
    ("16 steps", 16, "west", [".XX.", "..XX", ".XX.", "..XX"]),
    ("48 steps, 8 squares", 48, "west", [".XXXX...", "........", "X....XXX"]),
    ("48 steps, wall on the right", 48, "east", [".XX.", "..XX", "....", "....", ".XX.", "..XX"]),
    ("40 steps, wall on the right", 40, "east", ".XX... ..XX.. ....XX ...XX. XXX..X XXXX.. .XXXX. ..XXXX X..XXX XX..XX XXX..X XXXX..".split()),
    ("44 steps, wall on the right", 44, "east",
     ".XX..... ..XX.... ....XXXX ...XX... XXX..X.. .XXX..X. ..XXX..X X..XXX.. .X..XXX. ..X..XXX X..X..XX XX..X..X".split()),
    ("48 steps, 10 squares, wall on the right", 48, "east", (".XX....... ..XX...... ....XXXXXX ...XX..... XXX..X.... .XXX..X... ..XXX..X.. ...XXX..X. "
                                                             "....XXX..X X....XXX.. .X....XXX. ..X....XXX").split()),
]


def walk(black, x, y, d, west, goal):
    """The ant from (x, y) to the column `goal`: black squares, turns, columns. None if it does not get there."""
    black, turns, columns = set(black), [], []
    while x > goal if west else x < goal:
        white = (x, y) not in black
        turns.append(white)
        columns.append(x)
        black ^= {(x, y)}
        d = (d + (1 if white else 3)) % 4
        x, y = x + STEP[d][0], y + STEP[d][1]
        if len(turns) > 60000 or abs(y) > 90:
            return None
    return black, turns, columns


def period(turns):
    """The smallest number of steps after which the last turns repeat, seven times in a row."""
    return next((q for q in range(2, 200, 2) if len(turns) > 7 * q and turns[-6 * q:] == turns[-7 * q:-q]), None)


def begins(turns, columns, q, west):
    """The farthest column before the turns became regular."""
    i = len(turns) - q
    while i > 0 and turns[i - 1] == turns[i - 1 + q]:
        i -= 1
    return (min if west else max)(columns[:i + 1])


def piece(black, a, b):
    """The top row between the columns a and b, and the pattern below it."""
    top = max(y for x, y in black if a <= x < b)
    return top, {(x - a, y - top) for x, y in black if a <= x < b and y > top - 20}


def inner(pattern, shift=0):
    """The part that is compared: 40 columns, 12 rows. Right for walls that repeat after at most 32 squares."""
    return {(u + shift, v) for u, v in pattern if 32 <= u + shift < 72 and v > -12}


def check(steps, way, wall):
    """The number of new rows in each lap."""
    west, wide = way == "west", len(wall[0])
    black = {(x, -j) for j, row in enumerate(wall) for x in range(LENGTH) if row[x % wide] == "X"}
    a, b = (220, 300) if west else (LENGTH - 300, LENGTH - 220)
    same = inner(piece(black, a, b)[1])
    edge, top, parity, rows = (LENGTH - 90 if west else 90), 0, None, []
    for lap in range(LAPS):
        best, goal = None, 60 + 14 * lap                    # every lap ends a little before the one before it
        for up in (-1, 0, 1):
            for along in range(wide):
                for d in range(4):
                    x, y = (edge - 12 - along if west else edge + 12 + along), top + up
                    if parity is not None and (x + y + d) % 2 != parity:
                        continue
                    way_there = walk(black, x, y, d, west, goal if west else LENGTH - goal)
                    if not way_there or period(way_there[1]) != steps:
                        continue
                    height, pattern = piece(way_there[0], a, b)
                    if height <= top or all(inner(pattern, s) != same for s in range(wide)):
                        continue
                    e = begins(way_there[1], way_there[2], steps, west)
                    if (e > a + 90 if west else e < b - 90) and (best is None or (e > best[0]) == west):
                        best = e, height, (x + y + d) % 2, way_there[0]
        if not best:
            break
        rows.append(best[1] - top)
        edge, top, parity, black = best
    return rows


if __name__ == "__main__":
    for name, steps, way, wall in WALLS:
        rows = check(steps, way, wall)
        print(f"{name}: {len(rows)} laps of {steps} steps per period, new rows per lap {sorted(set(rows))}")
