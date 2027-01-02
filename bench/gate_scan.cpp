// Stream training labels. Each input is a little-endian frame of
// (curves, tiles), followed by curves x 64 int32 and tiles x 64 int32.
// All values are bounded by the checked grammar. No math library needed.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <vector>

using Row = std::array<int32_t, 64>;

static uint8_t width(const Row &v) {
    int l = -32768, r = 32768, best = 64*65536-1;
    while (l < r) {
        int b = l+(r-l)/2;
        int upper = v[0], lower = upper, i = 0, j = 0;
        for (int t = 1; t < 64; ++t) {
            int x = v[t]-t*b;
            if (x > upper) { upper = x; i = t; }
            if (x < lower) { lower = x; j = t; }
        }
        best = std::min(best, upper-lower);
        if (i > j) l = b+1;
        else r = b;
    }
    unsigned q = static_cast<unsigned>(best/64);
    uint8_t bits = 0;
    while (q) { q >>= 1; ++bits; }
    return bits;
}

static bool number(uint32_t &n) {
    uint8_t data[4];
    if (std::fread(data, 1, 4, stdin) != 4) return false;
    n = 0;
    for (int i=3; i>=0; --i) n = (n<<8) | data[i];
    return true;
}

static bool read(Row &z, int low, int high) {
    for (auto &x : z) {
        uint32_t w;
        if (!number(w)) return false;
        int64_t u = w;
        if (w >= (1u << 31)) u -= (int64_t{1} << 32);
        if (u < low || u > high) return false;
        x = static_cast<int32_t>(u);
    }
    return true;
}

int main() {
    uint32_t m, n;
    if (!number(m) || !number(n) || m == 0 || m > 8192 || n > 65536) return 1;
    std::vector<Row> curves(m);
    for (auto &curve : curves) if (!read(curve, -2000000, 2000000)) return 2;
    std::vector<uint8_t> labels(m);
    Row y, v;
    for (unsigned r=0; r<n; ++r) {
        if (!read(y, 0, 65535)) return 3;
        for (unsigned j=0; j<m; ++j) {
            for (int t=0; t<64; ++t) v[t] = 64*y[t]-curves[j][t];
            labels[j] = width(v);
        }
        if (std::fwrite(labels.data(), 1, m, stdout) != m) return 4;
    }
    if (std::fgetc(stdin) != EOF || std::ferror(stdin) || std::fflush(stdout)) return 5;
    return 0;
}
