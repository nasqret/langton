"""Langton's ant on an infinite white grid with finitely many black squares.

Rule: on a white square turn right, on a black square turn left, flip the
square, step forward. Coordinates are (x, y) with x to the east and y to the
north. Headings are 0, 1, 2, 3 for north, east, south, west.
"""

HEADINGS = "NESW"
STEP = ((0, 1), (1, 0), (0, -1), (-1, 0))
PERIOD = 104                            # of the highway


def walk(black, pos, heading, steps):
    """Run the ant. Return (turns, black, pos, heading).

    turns is a bytearray with 1 for a left turn (black square) and 0 for a
    right turn (white square).
    """
    board = set(map(tuple, black))
    x, y = pos
    h = heading
    turns = bytearray(steps)
    for t in range(steps):
        p = (x, y)
        if p in board:
            board.discard(p)
            turns[t] = 1
            h = (h + 3) & 3
        else:
            board.add(p)
            h = (h + 1) & 3
        dx, dy = STEP[h]
        x += dx
        y += dy
    return turns, board, (x, y), h


def trace(word, pos, heading):
    """Follow a word of turns without looking at colours.

    Return (sites, pos, heading): the square on which each turn is made, then
    the pose after the last step.
    """
    x, y = pos
    h = heading
    sites = []
    for turn in word:
        sites.append((x, y))
        h = (h + 3) & 3 if turn else (h + 1) & 3
        dx, dy = STEP[h]
        x += dx
        y += dy
    return sites, (x, y), h


def repeats_forever(board, pos, heading):
    """The next 104 turns if the ant repeats them forever, else None.

    Decided exactly. Let d be the displacement of the next 104 steps and F the
    set of squares they read, together with the translates of these by d, 2d,
    3d and so on. If the board now and the board after the 104 steps, moved
    back by d, have the same black squares in F, then each later period meets
    the colours that the first one met. Both boards are finite, so only
    finitely many squares need comparing. A black square far ahead makes the
    answer None until the ant has dealt with it.
    """
    turns, later, end, h = walk(board, pos, heading, PERIOD)
    dx, dy = end[0] - pos[0], end[1] - pos[1]
    if h != heading or abs(dx) != 2 or abs(dy) != 2:
        return None

    def line(x, y):                     # squares that differ by a multiple of d
        return x * dy - y * dx, x % 2

    first = {}
    for x, y in trace(turns, pos, heading)[0]:
        place = (x - x % 2) // dx
        first[line(x, y)] = min(place, first.get(line(x, y), place))

    def ahead(x, y):
        return line(x, y) in first and (x - x % 2) // dx >= first[line(x, y)]

    now = {z for z in board if ahead(*z)}
    then = {(x - dx, y - dy) for x, y in later if ahead(x - dx, y - dy)}
    return turns if now == then else None


def highway(turns, board, pos, heading):
    """First step from which the ant stays on the highway, or None.

    turns are the turns made so far, board and pose are where they led.
    """
    more = repeats_forever(board, pos, heading)
    if more is None:
        return None
    word = bytes(turns) + bytes(more)
    i = len(word) - 1
    while i >= PERIOD and word[i] == word[i - PERIOD]:
        i -= 1
    return max(i - PERIOD + 1, 0)


def letters(turns):
    return "".join("L" if t else "R" for t in turns)


def bits(word):
    return bytes(1 if c == "L" else 0 for c in word)
