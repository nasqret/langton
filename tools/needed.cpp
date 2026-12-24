// Is every black square of a start needed? Leaves out one square at a time and follows the ant,
// and runs the start itself backwards to see whether it only is a later moment of a smaller one.
//
//     clang++ -std=c++20 -O3 tools/needed.cpp -o needed      (or g++ with -pthread)
//     ./needed starts.txt out.txt threads
//
// starts.txt   one start in a line, "count | anything | x,y x,y ...", the ant on 0,0 facing north
// out.txt      "line count highway other first last fewest from"
//     highway       squares without which the ant ends up on the highway
//     other         the remaining squares
//     first, last   the earliest and the latest step at which those highways begin
//     fewest        the fewest black squares met on the way back from the start
//     from          step, counted backwards, from which that walk repeats for ever, or -1 if not seen
#include <algorithm>
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <thread>
#include <vector>

constexpr int W = 2048, PERIOD = 104;

struct Ant {
    std::vector<uint8_t> grid = std::vector<uint8_t>(size_t(W) * W, 0);
    std::vector<int> touched;
    std::vector<uint8_t> turns;
    int x0 = 0, x1 = 0, y0 = 0, y1 = 0, same = 0;

    void lay(const std::vector<int>& black, int skip) {
        for (int p : touched) grid[size_t(p)] = 0;
        touched.clear(), turns.clear();
        x0 = y0 = x1 = y1 = W / 2, same = 0;
        for (size_t i = 0; i < black.size(); i++) {
            if (int(i) == skip) continue;
            grid[size_t(black[i])] = 1, touched.push_back(black[i]);
            widen(black[i] % W, black[i] / W);
        }
    }
    void widen(int x, int y) { x0 = std::min(x0, x), x1 = std::max(x1, x), y0 = std::min(y0, y), y1 = std::max(y1, y); }

    // Twenty equal periods in a row, and the ant is outside of everything it had touched before them:
    // only white squares lie ahead, so the same 104 turns go on for ever.
    bool away(int t, int colour, int x, int y) {
        turns.push_back(uint8_t(colour));
        same = t >= PERIOD && turns[size_t(t - PERIOD)] == colour ? same + 1 : 0;
        if (same < PERIOD) widen(x, y);
        return same > 20 * PERIOD && (x < x0 - 24 || x > x1 + 24 || y < y0 - 24 || y > y1 + 24);
    }

    int highway(const std::vector<int>& black, int skip, int limit) {
        lay(black, skip);
        int p = W / 2 + W / 2 * W, d = W, e = 1;               // d ahead, e to the right
        for (int t = 0; t < limit; t++) {
            uint8_t& q = grid[size_t(p)];
            const int c = q;
            q ^= 1, touched.push_back(p);
            const int nd = c ? -e : e, ne = c ? d : -d;
            d = nd, e = ne, p += nd;
            if (away(t, c, p % W, p / W)) return t - same - PERIOD + 1;
            if (p % W < 4 || p % W > W - 5 || p / W < 4 || p / W > W - 5) return -2;
        }
        return -1;
    }

    // The walk before the start. On its highway the number of black squares only grows from period to period.
    int back(const std::vector<int>& black, int limit, int& from) {
        lay(black, -1);
        int p = W / 2 + W / 2 * W, d = W, e = 1, n = int(black.size()), fewest = n;
        from = -1;
        for (int t = 0; t < limit; t++) {
            p -= d;
            uint8_t& q = grid[size_t(p)];
            q ^= 1, touched.push_back(p), n += q ? 1 : -1;
            fewest = std::min(fewest, n);
            if (away(t, q, p % W, p / W)) { from = t - same - PERIOD + 1; break; }
            const int od = q ? e : -e, oe = q ? -d : d;        // the turn on colour q led to d
            d = od, e = oe;
            if (p % W < 4 || p % W > W - 5 || p / W < 4 || p / W > W - 5) break;
        }
        return fewest;
    }
};

int main(int argc, char** argv) {
    if (argc < 4) return std::puts("needed starts.txt out.txt threads"), 1;
    std::vector<std::vector<int>> starts;
    FILE* f = std::fopen(argv[1], "r");
    std::vector<char> line(200000);
    while (f && std::fgets(line.data(), int(line.size()), f)) {
        char* q = std::strrchr(line.data(), '|');
        std::vector<int> b;
        int x, y, n;
        for (q = q ? q + 1 : line.data(); std::sscanf(q, " %d,%d%n", &x, &y, &n) == 2; q += n) b.push_back(W / 2 + x + (W / 2 + y) * W);
        starts.push_back(b);
    }
    FILE* out = std::fopen(argv[2], "w");
    std::atomic<size_t> next{0};
    std::mutex gate;
    std::vector<std::thread> team;
    int good = 0;
    for (int i = 0; i < std::atoi(argv[3]); i++) team.emplace_back([&] {
        Ant a;
        for (size_t j; (j = next++) < starts.size();) {
            const auto& b = starts[j];
            int yes = 0, no = 0, first = 1 << 30, last = 0, from = -1;
            for (int k = 0; k < int(b.size()); k++) {
                const int t = a.highway(b, k, 1500000);
                if (t >= 0) yes++, first = std::min(first, t), last = std::max(last, t);
                else no++;
            }
            const int fewest = a.back(b, 1500000, from);
            std::lock_guard<std::mutex> lock(gate);
            good += no == 0 && from >= 0 && fewest == int(b.size());
            std::fprintf(out, "%zu %zu %d %d %d %d %d %d\n", j, b.size(), yes, no, yes ? first : 0, last, fewest, from);
        }
    });
    for (auto& t : team) t.join();
    std::fclose(out);
    std::printf("%zu starts, %d of them need every square and never had fewer\n", starts.size(), good);
}
