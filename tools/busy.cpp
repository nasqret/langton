// The busy ant: the latest start of the highway over all starts with at most N black squares, none more than RMAX rows or columns away
// from the ant. The ant starts on 0,0 and faces north, its own square may be black.
//     g++ -std=c++20 -O3 -mcpu=native -pthread busy.cpp -o busy && ./busy N RMAX [THREADS]
// Only squares that the ant enters count, so all starts are found by one walk down a tree: at every first visit within the radius the
// square is either white, and the walk goes on, or it is black, and a new branch begins. The onset is the number of moves before the
// final run of turns with period 104 (empty grid: 9977). A walk ends when the last 3 periods agree and the ant is more than 9
// diagonals outside of all that was black or visited before them, on the side to which the period moves it. A walk that may still get
// a black square also goes on until it has left the radius for good.
// Output: for each n one line per radius at which the maximum grows:  n R steps x,y x,y ...
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <algorithm>
#include <mutex>
#include <thread>
#include <vector>
using namespace std; typedef uint64_t u64;
const int S = 2048, H = S / 2, W = S / 64, P = 104, DX[4] = {0, 1, 0, -1}, DY[4] = {1, 0, -1, 0};
struct State {
    vector<u64> black = vector<u64>(S * W), seen = vector<u64>(S * W); int lo = H, hi = H - 1;       // rows in use
    int x = H, y = H, d = 0; long t = 0; int same = 0; uint8_t turn[P] = {}; int px[P], py[P];        // the last 104 turns and places
    int a0 = 1 << 20, a1 = -(1 << 20), b0 = 1 << 20, b1 = -(1 << 20);                                  // box of all visited squares, in x+y and x-y
    int k = 0, sx[8], sy[8];
    void copy(const State& o) {
        for (int r = lo; r <= hi; r++) if (r < o.lo || r > o.hi) memset(&black[r * W], 0, W * 8), memset(&seen[r * W], 0, W * 8);
        if (o.lo <= o.hi) memcpy(&black[o.lo * W], &o.black[o.lo * W], (o.hi - o.lo + 1) * W * 8), memcpy(&seen[o.lo * W], &o.seen[o.lo * W], (o.hi - o.lo + 1) * W * 8);
        lo = o.lo; hi = o.hi; x = o.x; y = o.y; d = o.d; t = o.t; same = o.same; memcpy(turn, o.turn, P); memcpy(px, o.px, sizeof px); memcpy(py, o.py, sizeof py);
        a0 = o.a0; a1 = o.a1; b0 = o.b0; b1 = o.b1; k = o.k; memcpy(sx, o.sx, sizeof sx); memcpy(sy, o.sy, sizeof sy);
    }
};
struct Best { long steps = -1; int k = 0, sx[8], sy[8]; };
int N, R; vector<vector<Best>> best; mutex lock_; atomic<long> walks{0}, steps{0}, trouble{0};
struct Worker {
    vector<State> stack = vector<State>(9); vector<vector<Best>> mine; long w = 0, s = 0;
    Worker() : mine(N + 1, vector<Best>(R + 1)) {}
    void done(const State& q, long onset) { int r = 0; for (int i = 0; i < q.k; i++) r = max({r, abs(q.sx[i]), abs(q.sy[i])}); Best& b = mine[q.k][r]; w++;
        if (onset > b.steps) { b.steps = onset; b.k = q.k; memcpy(b.sx, q.sx, sizeof q.sx); memcpy(b.sy, q.sy, sizeof q.sy); } }
    // follow q to its highway; at every new square within the radius a branch, given to f if this is the level to collect, else walked
    void go(State& q, int level, vector<State>* collect) {
        int b0a = q.a0, b0b = q.a1, b0c = q.b0, b0d = q.b1; long since = q.t;                          // the box before the last 3 periods, moved up now and then
        int n0 = q.a0, n1 = q.a1, n2 = q.b0, n3 = q.b1;
        for (;;) {
            if (q.x < 2 || q.y < 2 || q.x > S - 3 || q.y > S - 3 || q.t > 200000000) { trouble++; return; }
            if (q.y < q.lo) q.lo = q.y; if (q.y > q.hi) q.hi = q.y;
            int i = q.y * W + (q.x >> 6); u64 m = 1ull << (q.x & 63); int cx = q.x - H, cy = q.y - H;
            if (!(q.seen[i] & m)) {
                q.seen[i] |= m; int a = cx + cy, b = cx - cy; q.a0 = min(q.a0, a); q.a1 = max(q.a1, a); q.b0 = min(q.b0, b); q.b1 = max(q.b1, b);
                if (q.k < N && abs(cx) <= R && abs(cy) <= R) {
                    State& c = stack[level + 1]; c.copy(q); c.black[i] |= m; c.sx[c.k] = cx; c.sy[c.k] = cy; c.k++;
                    if (collect) collect->push_back(c); else { step(c, i, m); go(c, level + 1, nullptr); }
                }
            }
            step(q, i, m); s++;
            if (q.same == 0) since = q.t, n0 = q.a0, n1 = q.a1, n2 = q.b0, n3 = q.b1;                   // the box when the pattern was broken last
            if (q.same >= 3 * P && q.same % P == 0) {
                int j = q.t % P, vx = q.x - q.px[j], vy = q.y - q.py[j], a = q.x + q.y - 2 * H, b = q.x - q.y;          // px, py: the place 104 moves ago
                if (abs(vx) == 2 && abs(vy) == 2 && (vx == vy ? (vx > 0 ? a > n1 + 9 : a < n0 - 9) : (vx > 0 ? b > n3 + 9 : b < n2 - 9))
                    && (q.k >= N || (q.x - H) * vx / 2 > R + 12 || (q.y - H) * vy / 2 > R + 12)) { done(q, q.t - q.same - P); return; }
            }
        }
    }
    static void step(State& q, int i, u64 m) {
        int j = q.t % P; bool white = !(q.black[i] & m); q.black[i] ^= m; q.d = (q.d + (white ? 1 : 3)) & 3;
        if (q.t >= P && q.turn[j] == white) q.same++; else q.same = 0;
        q.turn[j] = white; q.px[j] = q.x; q.py[j] = q.y; q.x += DX[q.d]; q.y += DY[q.d]; q.t++;
    }
};
int main(int c, char** v) {
    N = atoi(v[1]); R = atoi(v[2]); int T = c > 3 ? atoi(v[3]) : 1; best.assign(N + 1, vector<Best>(R + 1));
    vector<State> tasks; { Worker w; State root; for (int i = 0; i < P; i++) root.px[i] = root.py[i] = -9999; w.go(root, 0, &tasks); best = w.mine; walks += w.w; steps += w.s; }
    atomic<size_t> next{0}; vector<thread> pool;
    for (int i = 0; i < T; i++) pool.emplace_back([&] { Worker w; for (size_t j; (j = next++) < tasks.size();) { State& q = w.stack[1]; q.copy(tasks[tasks.size() - 1 - j]); w.go(q, 1, nullptr); }
        lock_guard<mutex> g(lock_); walks += w.w; steps += w.s; for (int n = 0; n <= N; n++) for (int r = 0; r <= R; r++) if (w.mine[n][r].steps > best[n][r].steps) best[n][r] = w.mine[n][r]; });
    for (auto& t : pool) t.join();
    for (int n = 0; n <= N; n++) { long top = -1; for (int r = 0; r <= R; r++) { const Best* b = nullptr; for (int k = 0; k <= n; k++) if (best[k][r].steps > top && (!b || best[k][r].steps > b->steps)) b = &best[k][r];
        if (b) { top = b->steps; printf("%d %d %ld", n, r, top); for (int i = 0; i < b->k; i++) printf(" %d,%d", b->sx[i], b->sy[i]); puts(""); } } }
    printf("all starts with at most %d squares and radius %d: %ld walks, %ld steps, trouble %ld\n", N, R, (long)walks, (long)steps, (long)trouble); return trouble > 0;
}
