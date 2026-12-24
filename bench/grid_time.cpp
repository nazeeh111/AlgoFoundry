// One process, one data set, one index. Read all queries before timing.
// Emit every answer for cross-checking after stopping both clocks.
#include "grid_history.hpp"
#include <sys/resource.h>
#include <chrono>
#include <ctime>
#include <iomanip>
#include <iostream>
#include <string>

using namespace af::rect;

namespace {
using Wall = std::chrono::steady_clock;
struct Stamp {
    std::clock_t cpu = std::clock();
    Wall::time_point wall = Wall::now();
};
void describe(const char* field, Stamp a, Stamp b) {
    std::cerr << "\"" << field << "\":{\"cpu\":"
              << double(b.cpu-a.cpu)/CLOCKS_PER_SEC << ",\"wall\":"
              << std::chrono::duration<double>(b.wall-a.wall).count() << "},";
}
std::uint64_t memory() {
    rusage u{};
    if (getrusage(RUSAGE_SELF,&u)) throw std::runtime_error("no resource usage");
#if defined(__APPLE__)
    return std::uint64_t(u.ru_maxrss);
#elif defined(__linux__)
    return std::uint64_t(u.ru_maxrss)*1024;
#else
    return 0;
#endif
}
template<class T>
void benchmark(Index w,Index h,const vector<Add>& a,const vector<Box>& q) {
    if (a.empty() || q.size()<a.size()) throw std::invalid_argument("benchmark sizes");
    vector<Best> output(q.size());
    auto start=memory();
    Stamp s;
    T g(w,h,a);
    Stamp built;
    for (std::size_t i=0;i<a.size();++i) output[i]=g.query(q[i]);
    Stamp one;
    for (std::size_t i=a.size();i<q.size();++i) output[i]=g.query(q[i]);
    Stamp all;
    auto peak=memory();
    std::cerr << std::setprecision(12) << "{";
    describe("build",s,built);
    describe("first",built,one);
    describe("all",built,all);
    std::cerr << "\"prebuild_rss\":" << start << ",\"peak_rss\":" << peak
              << ",\"bytes\":" << g.bytes() << "}\n";
    for (auto r:output)
        std::cout << r.value << ' ' << r.count << ' ' << r.x << ' ' << r.y << '\n';
}
}
int main(int argc,char** argv) {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    if (argc==2 && std::string(argv[1])=="--version") {
        std::cout << __VERSION__ << '\n';
        return 0;
    }
    Index w,h,m,n;
    if (argc!=2 || !(std::cin>>w>>h>>m>>n)) return 1;
    vector<Add> a(m);
    vector<Box> q(n);
    for (auto& [b,v]:a)
        if (!(std::cin>>b.x0>>b.x1>>b.y0>>b.y1>>v)) return 2;
    for (auto& b:q)
        if (!(std::cin>>b.x0>>b.x1>>b.y0>>b.y1)) return 2;
    std::string mode(argv[1]);
    if (mode=="blocked") benchmark<Grid>(w,h,a,q);
    else if (mode=="binary") benchmark<BinaryGrid>(w,h,a,q);
    else if (mode=="history") benchmark<control::History>(w,h,a,q);
    else return 3;
}
