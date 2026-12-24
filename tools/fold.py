"""A finite check that Langton's ant never settles into a highway.

The walk of every known example becomes an expanding square spiral. From some
step t0 on it splits into double laps Q_0, Q_1, Q_2, ... with

    Q_m = V^(a_1 + k_1 m) W_1  V^(a_2 + k_2 m) W_2  ...  V^(a_n + k_n m) W_n,

where V is one fixed word of 32 turns that carries the ant 4 squares along a
wall and the W_i are fixed words for the corners and joints. Each double lap
copies the previous one through a fold f of the plane. In each coordinate f
fixes a central band and moves everything outside the band 4 squares towards
it.

check() verifies, with integers only:

  1. from the literal starting board the ant reaches step t0 and then reads
     Q_0 and Q_1;
  2. every letter of the pattern occupies in Q_1 exactly the preimage under f
     of the squares it occupies in Q_0;
  3. the finite set D of squares where the board before Q_1 differs from the
     folded board before Q_0 never comes near the ant: no iterated image of D
     under f is a square read in Q_0;
  4. the starting poses of the double laps form an arithmetic progression;
  5. W_1 differs from a continued run of V.

Points 1 to 4 give, by induction on m, that the ant reads Q_m for every m.
Point 5 then excludes every eventual period, 104 included, because the runs of
V in front of W_1 grow without bound. The proof is written out in the book,
chapter "Why a finite check is enough".

search() only proposes the data for check(). Nothing depends on it being right.

Method: B. Gundersen's folding induction (Hexagon 2612.04270), in the double
lap form of offroad-ant that P. Cai's note "Twelve black squares suffice"
explains. This program shares no code with theirs.
"""

import json
import sys

from ant import bits, highway, letters, trace, walk

WALL = bits("RRRLRLLLLRRRRLRLLLLRLRRRRLLLLRLR")
UNIT = 4


class Rejected(Exception):
    """The proposed certificate does not hold."""


class Highway(Rejected):
    """The ant reaches the highway, proved, from step self.onset on."""

    def __init__(self, onset):
        super().__init__(f"the ant is on the highway from step {onset}")
        self.onset = onset


def need(condition, message):
    if not condition:
        raise Rejected(message)


# --- the fold -------------------------------------------------------------

def fold1(v, band):
    lo, hi = band
    if v < lo:
        return v + UNIT
    if v >= hi:
        return v - UNIT
    return v


def pull_back(u, v, band):
    """Preimage under fold1 of the progression u, u+4, ..., v.

    On one residue class mod 4 the fold is nondecreasing and onto, so the
    preimage is again a progression. Return its two ends.
    """
    lo, hi = band
    first = lo + (u - lo) % UNIT            # least fixed point in the class
    last = hi - 1 - (hi - 1 - u) % UNIT     # greatest fixed point
    left = u - UNIT if u <= first else (u if u <= last else u + UNIT)
    right = v + UNIT if v >= last else (v if v >= first else v - UNIT)
    return left, right


# --- labels ----------------------------------------------------------------

def lap_word(segments, m):
    return b"".join(WALL * (a + k * m) + w for a, k, w in segments)


def label_sets(segments, m, pos, heading):
    """The squares visited by each label of Q_m, as products of progressions.

    A label is a letter of some W_i, or a letter of V within the i-th run. The
    second kind is visited once per copy of V, each copy 4 squares further on.
    """
    sets = []
    for a, k, word in segments:
        copies = a + k * m
        sites, end, h = trace(WALL, pos, heading)
        need(h == heading, "V must restore the heading")
        dx, dy = end[0] - pos[0], end[1] - pos[1]
        need(sorted((abs(dx), abs(dy))) == [0, UNIT], "V must travel 4 squares")
        need(copies >= 1, "every run needs at least one copy of V")
        for x, y in sites:
            x2, y2 = x + dx * (copies - 1), y + dy * (copies - 1)
            sets.append((min(x, x2), max(x, x2), min(y, y2), max(y, y2)))
        pos = (pos[0] + dx * copies, pos[1] + dy * copies)
        sites, pos, heading = trace(word, pos, heading)
        sets.extend((x, x, y, y) for x, y in sites)
    return sets, pos, heading


# --- the check ---------------------------------------------------------------

def check(board, cert):
    """Verify cert for board. Return the measured facts, or raise Rejected."""
    black = [tuple(c) for c in board["black"]]
    need(len(set(black)) == len(black), "a black square is listed twice")
    segments = [(s["a"], s["k"], bits(s["word"])) for s in cert["segments"]]
    need(all(k >= 0 for _, k, _ in segments), "runs of V may not shrink")
    need(segments[0][1] >= 1, "the first run of V must grow")
    band_x, band_y = cert["band_x"], cert["band_y"]
    for lo, hi in (band_x, band_y):
        need(hi - lo >= UNIT, "the central band must be at least 4 wide")

    # 1. Replay from the literal start.
    t0 = cert["from"]
    q0, q1 = lap_word(segments, 0), lap_word(segments, 1)
    _, b0, p0, h0 = walk(black, board["ant"], board["heading"], t0)
    turns, b1, p1, h1 = walk(b0, p0, h0, len(q0))
    need(bytes(turns) == q0, "the walk does not read Q_0 at step t0")
    turns, b2, p2, h2 = walk(b1, p1, h1, len(q1))
    need(bytes(turns) == q1, "the walk does not read Q_1 after Q_0")

    # 4. Poses in arithmetic progression.
    need(h0 == h1 == h2, "a double lap must restore the heading")
    shift = (p1[0] - p0[0], p1[1] - p0[1])
    need((p2[0] - p1[0], p2[1] - p1[1]) == shift, "the shift must be constant")

    # 2. Every label is pulled back by the fold.
    e0, end0, _ = label_sets(segments, 0, p0, h0)
    e1, end1, _ = label_sets(segments, 1, p1, h1)
    need(end0 == p1 and end1 == p2, "the geometry disagrees with the walk")
    for (x0, x1, y0, y1), want in zip(e0, e1):
        got = pull_back(x0, x1, band_x) + pull_back(y0, y1, band_y)
        need(got == want, "a label is not the preimage of its earlier self")

    # 3. The discrepancies stay out of the ant's way.
    read = set(trace(q0, p0, h0)[0])

    def fold(z):
        return fold1(z[0], band_x), fold1(z[1], band_y)

    pulled = set()
    for x, y in b0:
        for u in (x - UNIT, x, x + UNIT):
            for v in (y - UNIT, y, y + UNIT):
                if fold((u, v)) == (x, y):
                    pulled.add((u, v))
    differ = b1 ^ pulled
    images, frontier = set(), differ
    while frontier:
        frontier = {fold(z) for z in frontier} - images
        images |= frontier
    need(not images & read, "a discrepancy meets a square that is read")

    # 5. W_1 leaves the pattern of V.
    word = segments[0][2]
    leaves = next((i for i, t in enumerate(word) if t != WALL[i % 32]), None)
    need(leaves is not None, "W_1 merely continues V")

    gain = len(b1) - len(b0)
    need(len(b2) - len(b1) == gain, "the gain must be constant")
    growth = 32 * sum(k for _, k, _ in segments)
    xs = [x for x, _ in black]
    ys = [y for _, y in black]
    return {
        "black": len(black),
        "box": [max(xs) - min(xs) + 1, max(ys) - min(ys) + 1],
        "from": t0,
        "pose": [p0[0], p0[1], h0],
        "population": len(b0),
        "lap": len(q0),
        "lap_growth": growth,
        "shift": list(shift),
        "gain": gain,
        "runs": len(segments),
        "labels": len(e0),
        "read": len(read),
        "differ": len(differ),
        "images": len(images),
        "leaves_at": leaves,
    }


def settles(board, cert):
    """First step from which the turns follow the final pattern exactly.

    Continue the pattern of cert backwards, to Q_-1, Q_-2, ..., as long as no
    run of V would have negative length, and compare with the actual walk.
    """
    t = cert["from"]
    turns, *_ = walk(board["black"], board["ant"], board["heading"], t)
    turns = bytes(turns)
    m = -1
    while t > 0:
        for s in reversed(cert["segments"]):
            copies = s["a"] + s["k"] * m
            for piece in (bits(s["word"]), WALL * max(copies, 0)):
                for letter in reversed(piece):
                    if t == 0 or turns[t - 1] != letter:
                        return t
                    t -= 1
            if copies < 0:
                return t
        m -= 1
    return t


# --- proposing a certificate -------------------------------------------------

def propose(turns):
    """Look for the double laps in the recorded turns. Yield candidates."""
    word = bytes(turns)
    n = len(word)
    # Maximal stretches that begin with V and keep repeating it.
    runs = []
    i = word.find(WALL)
    while i >= 0:
        j = i
        while word.startswith(WALL, j):
            j += 32
        runs.append((i, (j - i) // 32))
        i = word.find(WALL, j)
    if runs and runs[-1][0] + 32 * runs[-1][1] + 64 > n:
        runs.pop()                       # the last run may be cut off
    for per in range(4, 33):             # runs of V in one double lap
        need_runs = 3 * per
        if len(runs) < need_runs + 1:
            break
        tail = runs[-need_runs - 1:]

        def fixed(rs, i):
            return word[rs[i][0] + 32 * rs[i][1]:rs[i + 1][0]]

        grow = [tail[i + per][1] - tail[i][1] for i in range(per)]
        if any(g not in (0, 1, 2) for g in grow) or 32 * sum(grow) != 512:
            continue
        if any(tail[i + 2 * per][1] - tail[i + per][1] != grow[i] for i in range(per)):
            continue
        if any(fixed(tail, i) != fixed(tail, i + per) for i in range(2 * per)):
            continue
        # Extend backwards as far as the same pattern holds.
        base = len(runs) - need_runs - 1
        first = base
        while first > 0:
            i = first - 1
            j = i + per
            if (runs[j][1] - runs[i][1] == grow[(i - base) % per]
                    and fixed(runs, i) == fixed(runs, j)):
                first = i
            else:
                break
        for s in range(first, base + per):
            segs = []
            for i in range(s, s + per):
                g = grow[(i - base) % per]
                segs.append({"a": runs[i][1], "k": g, "word": letters(fixed(runs, i))})
            if segs[0]["k"] < 1:
                continue
            yield {"from": runs[s][0], "segments": segs}


def bands(board, cert):
    """Choose the central bands that pull the labels back correctly."""
    segments = [(s["a"], s["k"], bits(s["word"])) for s in cert["segments"]]
    q0 = lap_word(segments, 0)
    _, b0, p0, h0 = walk(board["black"], board["ant"], board["heading"], cert["from"])
    _, _, p1, h1 = walk(b0, p0, h0, len(q0))
    e0, _, _ = label_sets(segments, 0, p0, h0)
    e1, _, _ = label_sets(segments, 1, p1, h1)
    out = []
    for axis in (0, 2):
        pairs = {(a[axis], a[axis + 1], b[axis], b[axis + 1]) for a, b in zip(e0, e1)}
        span = [v for p in pairs for v in p]
        good = None
        for lo in range(min(span), max(span)):
            for hi in range(max(span), lo + UNIT - 1, -1):
                if all(pull_back(u, v, (lo, hi)) == (s, t) for u, v, s, t in pairs):
                    good = [lo, hi]
                    break
            if good:
                break
        if not good:
            return None
        out.append(good)
    return out


def search(board, limit=400_000, at=None):
    """Return (cert, facts), or raise Rejected with what was seen instead.

    With `at`, only accept a certificate that starts at that step.
    """
    steps = 40_000
    last = "no regular spiral seen"
    while True:
        turns, *state = walk(board["black"], board["ant"], board["heading"], steps)
        onset = highway(turns, *state)
        if onset is not None:
            raise Highway(onset)
        for cert in propose(turns):
            if at is not None and cert["from"] != at:
                continue
            try:
                found = bands(board, cert)
                if found:
                    cert["band_x"], cert["band_y"] = found
                    return cert, check(board, cert)
            except Rejected as why:
                last = str(why)
        if steps >= limit:
            raise Rejected(f"{last} within {steps} steps")
        steps = min(steps * 2, limit)


if __name__ == "__main__":
    data = json.load(open(sys.argv[1]))
    for entry in data["boards"] if "boards" in data else [data]:
        try:
            cert, facts = search(entry)
            print(entry.get("id", "board"), "never builds a highway", json.dumps(facts))
        except Rejected as why:
            print(entry.get("id", "board"), "NOT CERTIFIED:", why)
