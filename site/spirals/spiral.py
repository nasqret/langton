"""Does a start of Langton's ant grow for ever as a spiral?   python3 spiral.py 25568   (needs spirals.json in the same folder; without a number it checks all starts)

Two blocks A and B of the walk are recorded. Each has a whole number of laps. The program checks:
1. B is A with two more copies of a word of 32 turns in each of its long straight stretches, and every other piece of A comes again in B, moved outwards by four squares.
2. Two strips, each four squares wide, cut every growing stretch once. Let F move every square outside the strips by four towards them. The board before B is the board before A moved outwards, except for a set D of squares, and no image of D under
   F, F(F), ... is a square that A visits.
Then the block after B arises from B in the same way as B from A, and so on without end: the walk never repeats and there is no highway. As a control one square of the board is changed. Then the check must fail.
The idea of folding the plane is Benjamin Gundersen's. The program is by Bartosz Naskręcki with Claude Code.
Free to use under the licence of our repository, BSD Zero Clause. For the lists of squares see LICENCES.txt."""
import base64, json, pathlib, sys, zlib
BOARDS = json.loads((pathlib.Path(__file__).parent / 'spirals.json').read_text()); PROOFS = {str(p['squares']): p for d in BOARDS for p in d['proofs']}
def squares(p):
    bits = base64.b64decode(p['bits']) if 'bits' in p else zlib.decompress(base64.b64decode(p['zip'])); (x0, y0), (w, h) = p['corner'], p['size']
    return {(x0 + n % w, y0 + n // w) for n in range(w * h) if bits[n >> 3] >> (n & 7) & 1}
def check(p):
    global board, at
    black = squares(p); assert len(black) == p['squares']; T0, LAP, GROW = p['blocks']; board = set(black); at = (0, 0, 0)
    walk(T0); save = (set(board), at)
    for k in range(8):
        board, at = set(save[0]), save[1]
        for j in range(k): walk(LAP + GROW * j)
        try: return attempt(k, LAP, GROW)
        except AssertionError as e: why = e
    print('NOT PROVED:', why); return False
DX, DY = (0, 1, 0, -1), (1, 0, -1, 0)
def walk(n):
    global at; x, y, d = at; word = bytearray(); path = [at]
    for _ in range(n):
        p = (x, y); b = p in board; word.append(b); (board.remove if b else board.add)(p); d = (d + 1 + 2 * b) & 3; x += DX[d]; y += DY[d]; path.append((x, y, d))
    at = (x, y, d); return bytes(word), path
def runs(w):
    out = []; i = 0
    while i + 32 < len(w):
        h = i
        while i + 32 < len(w) and w[i] == w[i + 32]: i += 1
        if i - h >= 64: out.append((h, i + 32))
        i += 1
    return out
def attempt(k, LAP, GROW):
    """blocks k and k + 1"""
    b0 = set(board); S = at; A, P = walk(LAP + GROW * k); b1 = set(board); T = at; B, Q = walk(LAP + GROW * (k + 1)); U = at
    s = (T[0] - S[0], T[1] - S[1]); assert {abs(s[0]), abs(s[1])} == {4} and (U[0] - T[0], U[1] - T[1]) == s and S[2] == T[2] == U[2], 'no equal shift'
    G, K = runs(A), runs(B); assert len(G) == len(K), f'runs {len(G)} and {len(K)}'; H = []
    for (l, r), (p, q) in zip(G, K):
        extra = q - p - (r - l); assert extra in (0, 64), f'extra {extra}'
        if extra: H.append((l, l + (r - l) // 32 * 32))
    new = b''; prev = 0
    for l, r in H: new += A[prev:l] + A[l:l + 32] * 2; prev = l
    assert new + A[prev:] == B and 64 * len(H) == GROW, 'B is not A with longer runs'
    sig = lambda t, c: -1 if t < c else 1 if t >= c + 4 else 0
    fixed, fibre, prev = [], [], 0
    for l, r in H + [(len(A), len(A))]:
        fixed.append(P[prev:l + 1] if l < len(A) else P[prev:])
        if l == r: break
        a = (P[l + 32][0] - P[l][0], P[l + 32][1] - P[l][1]); assert sorted(map(abs, a)) == [0, 4]; n = (r - l) // 32
        for j in range(32):
            assert all(P[l + j + 32 * m][:2] == (P[l + j][0] + m * a[0], P[l + j][1] + m * a[1]) for m in range(n)); fibre.append((P[l + j][0], P[l + j][1], a, n))
        prev = r
    seenat = [{p[axis] for f in fixed for p in f} for axis in (0, 1)]
    def fits(axis, c):
        if any(c + i in seenat[axis] for i in range(4)): return False
        if any(not sig(p[axis], c) for f in fixed for p in f): return False
        for f in fibre:
            v, m, n = f[axis], f[2][axis], f[3]; e = v + m * (n - 1)
            if (not m and not sig(v, c)) or (m and not (min(v, e) < c and max(v, e) >= c + 4)): return False
        return True
    xs, ys = ([c for c in range(min(-1500, min(p[k] for p in P)), max(1500, max(p[k] for p in P))) if fits(k, c)] for k in (0, 1)); xs = xs[::max(1, len(xs) // 6)]; ys = ys[::max(1, len(ys) // 6)]; assert xs and ys, 'no bands'; good = None
    V = {p[:2] for p in P[:-1]}
    def closed(cx, cy, one):
        F = lambda p: (p[0] - 4 * sig(p[0], cx), p[1] - 4 * sig(p[1], cy)); back = lambda t, c: (t + 4 * sig(t, c),) if sig(t, c) else (t - 4, t, t + 4)
        D = one ^ {(u, v) for x, y in b0 for u in back(x, cx) for v in back(y, cy)}; E = D; seen = set(); depth = 0
        while E:
            E = {F(p) for p in E} - seen
            if E & V: return None
            seen |= E; depth += 1
        return len(D), len(seen), depth
    for cx in xs:
        for cy in ys:
            r = closed(cx, cy, b1)
            if r: good = good or (cx, cy, r)
    assert good, 'colours do not close'; cx, cy, r = good; q = lambda p: (sig(p[0], cx), sig(p[1], cy))
    for g, f in enumerate(fixed):       # every fixed piece lies in one quadrant and moves out with it, the longer runs join them
        z = q(f[0]); assert 0 not in z and all(q(p) == z for p in f); i = 0 if g == 0 else H[g - 1][1]
        assert all(Q[i + 64 * g + m] == (p[0] + 4 * z[0], p[1] + 4 * z[1], p[2]) for m, p in enumerate(f)), 'a piece is not moved as it should'
    assert (4 * q(S)[0], 4 * q(S)[1]) == s, 'the start of a block is not moved with its quadrant'
    assert closed(cx, cy, b1 ^ {T[:2]}) is None, 'the control must fail'
    print(f'PROVED. The ant never builds a highway. Two blocks of {len(A):,} and {len(B):,} moves after move {sum(LAP + GROW * j for j in range(k)) + START:,}, each moves the ant by {s}, {len(H)} straight stretches grow, {len(V):,} squares visited'); return True
for n in sys.argv[1:] or sorted(PROOFS, key=int):
    START = PROOFS[n]['blocks'][0]; print(n, 'black squares:', end=' ', flush=True); check(PROOFS[n])
