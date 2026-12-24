"""Find starting boards in text written by other people, and test them.

Texts are only searched for lists of coordinates. Nothing in them is executed.

    python3 tools/extract.py file ...      list the boards that pass the check
"""

import json
import re
import sys
from collections import namedtuple

from fold import Rejected, search

SMALLEST, LARGEST = 4, 99               # below 4 the highway is proved
FAR = 400                               # larger coordinates are something else
Found = namedtuple("Found", "black poses")

PAIR = re.compile(r"[(\[{⟨]\s*(-?\d{1,4})\s*[,;]\s*(-?\d{1,4})\s*[)\]}⟩]")
GLUE = re.compile(r"[\s,;&|/\\{}()\[\]\"'$:]*(?:\\(?:quad|allowbreak|ldots|,|;|:|!|\\)[\s,;&]*)*")
LINE = re.compile(r"^\s*(-?\d{1,4})[\s,;]+(-?\d{1,4})\s*$")
DRAWN = re.compile(r"^[ \t|]*([Xx#█■●*@1oO.·_0□○ -]{3,})[ \t|]*$")
INK = set("Xx#█■●*@1oO")
FACING = {"n": 0, "north": 0, "up": 0, "e": 1, "east": 1, "right": 1,
          "s": 2, "south": 2, "down": 2, "w": 3, "west": 3, "left": 3}


def pair(v):
    if isinstance(v, dict) and {"x", "y"} <= set(v):
        v = [v["x"], v["y"]]
    if (isinstance(v, list) and len(v) == 2
            and all(isinstance(c, int) and not isinstance(c, bool) and abs(c) <= FAR for c in v)):
        return tuple(v)
    return None


def from_json(value, poses=()):
    """Every list of coordinate pairs in a JSON value, with poses named nearby."""
    if isinstance(value, dict):
        here = [p for k, v in value.items() if re.search(r"ant|pos|start|origin", k, re.I) and (p := pair(v))]
        poses = tuple(here) + tuple(poses)
        for v in value.values():
            yield from from_json(v, poses)
    elif isinstance(value, list):
        cells = [pair(v) for v in value]
        if len(cells) >= SMALLEST and all(cells):
            yield Found(frozenset(cells), poses)
        else:
            for v in value:
                yield from from_json(v, poses)


def from_pairs(text):
    """Runs of (a, b) with only punctuation in between."""
    run, end = [], None
    for m in PAIR.finditer(text):
        if end is not None and GLUE.fullmatch(text, end, m.start()) is None:
            yield run
            run = []
        run.append((int(m[1]), int(m[2])))
        end = m.end()
    yield run


def from_lines(text):
    """Consecutive lines with two numbers each."""
    run = []
    for line in text.splitlines():
        m = LINE.match(line)
        if m:
            run.append((int(m[1]), int(m[2])))
        elif line.strip() and not line.lstrip().startswith(("#", "%", "--", "//")):
            yield run
            run = []
    yield run


def from_drawings(text):
    """Rows of ink and blank characters. The first row is the northernmost."""
    rows = []
    for line in [*text.splitlines(), "end"]:
        m = DRAWN.match(line)
        if m and line.strip("|- \t"):
            rows.append(m[1])
            continue
        if len(rows) >= 3 and max(map(len, rows)) - min(len(r.rstrip()) for r in rows) <= FAR:
            yield [(i, -j) for j, r in enumerate(rows) for i, c in enumerate(r) if c in INK]
        rows = []


def from_rle(text):
    """Golly's run length encoding."""
    for m in re.finditer(r"^x\s*=\s*\d+.*\n([0-9bo$\s]+!)", text, re.M):
        x = y = 0
        cells = []
        for n, c in re.findall(r"(\d*)([bo$!])", m[1]):
            n = int(n or 1)
            if c == "$":
                x, y = 0, y - n
            elif c == "o":
                cells += [(x + i, y) for i in range(n)]
                x += n
            elif c == "b":
                x += n
        yield cells


def candidates(text):
    """Distinct lists of 4 to 99 squares, smallest first."""
    text = text.replace("−", "-").replace("–", "-").replace("$-$", "-")
    text = re.sub(r"\s*:\s*(?:Int|ℤ|Z)\b", "", text)
    found = {}
    if text.lstrip()[:1] in "[{":
        try:
            for f in from_json(json.loads(text)):
                found.setdefault(f.black, set()).update(f.poses)
        except (ValueError, RecursionError):
            pass
    poses = set()
    for m in re.finditer(r"(?:ant|start|pos|origin|at)\w*[^\n()\[\]]{0,40}" + PAIR.pattern, text, re.I):
        poses.add((int(m[1]), int(m[2])))
    for source in (from_pairs, from_lines, from_drawings, from_rle):
        for cells in source(text):
            if len(cells) >= SMALLEST:
                found.setdefault(frozenset(cells), set()).update(sorted(poses)[:4])
    good = [Found(b, tuple(sorted(p))) for b, p in found.items()
            if SMALLEST <= len(b) <= LARGEST and all(abs(c) <= FAR for z in b for c in z)]
    return sorted(good, key=lambda f: (len(f.black), sorted(f.black)))


def certify(found, limit=160_000):
    """A board {black, ant, heading} that never builds a highway, or None.

    Sources differ in their conventions, so try the four headings and both
    orientations, at the origin and at every place named as the ant's. What
    comes back has passed fold.check, whatever the source meant.
    """
    for mirror in (1, -1):
        black = sorted([mirror * x, y] for x, y in found.black)
        for x, y in dict.fromkeys([(0, 0), *found.poses]):
            for heading in range(4):
                board = {"black": black, "ant": [mirror * x, y], "heading": heading}
                try:
                    search(board, limit)
                    return board
                except Rejected:
                    pass
    return None


if __name__ == "__main__":
    for name in sys.argv[1:]:
        with open(name, encoding="utf-8", errors="replace") as file:
            for f in candidates(file.read()):
                board = certify(f)
                if board:
                    print(f"{name}: {len(f.black)} black squares never build a highway, "
                          f"ant at {tuple(board['ant'])} heading {'NESW'[board['heading']]}")
