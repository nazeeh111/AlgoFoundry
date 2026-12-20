// Each timed invocation includes input validation, allocation and all rows.
// Validation of results and formatting are outside both clocks.
#include "../kernels/row_controls.hpp"
#include <algorithm>
#include <array>
#include <chrono>
#include <ctime>
#include <iostream>
#include <random>
#include <string>

namespace {
using namespace af;
using Clock=std::chrono::steady_clock;
using Method=MatrixRows(*)(const Ints &,const Ints &);
Scalar cpu() {
    timespec now{};
    require(clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&now)==0,"process time");
    return Scalar(now.tv_sec)*1000000000+now.tv_nsec;
}
Scalar wall() {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now().time_since_epoch()).count();
}
void print(const Values &x) {
    for(std::size_t j=0;j<x.size();++j) std::cout<<(j?" ":"")<<x[j];
    std::cout<<'\n';
}

void compare(const std::string &name,const Ints &p,const Ints &w,std::uint32_t seed) {
    std::mt19937 rng(seed);
    int n=int(p.size());
    const std::array<Method,3> run={RowsProgram::run,CountsSweep::run,Columns::run};
    const std::string title[]={"projection","counts","columns"};
    const std::size_t scratch[]={RowsProgram::scratch(n),CountsSweep::scratch(n),Columns::scratch(n)};
    auto truth=CountsSweep::run(p,w);
    Ints order{0,1};
    if(n<=1024) order.push_back(2);
    std::cout<<name<<" "<<n<<" "<<order.size()<<"\n";
    print(truth.first);
    print(truth.mixed);
    int repeats[3]{};
    for(int i:order) {
        Scalar begin=cpu();
        auto rows=run[i](p,w);
        auto dt=cpu()-begin;
        require(rows==truth,"warm-up disagreement");
        repeats[i]=std::clamp(int(1200000/std::max<Scalar>(1,dt)),1,std::min(2048,500000/n));
    }
    for(int round=0;round<11;++round) {
        std::shuffle(order.begin(),order.end(),rng);
        for(int i:order) {
            vector<MatrixRows> rows;
            rows.reserve(repeats[i]);
            Scalar wc=wall(),pc=cpu();
            for(int j=0;j<repeats[i];++j) rows.emplace_back(run[i](p,w));
            Scalar elapsed=cpu()-pc,duration=wall()-wc;
            for(auto &r:rows) require(r==truth,"timed result disagreement");
            std::cout<<name<<','<<n<<','<<title[i]<<','<<round<<','<<repeats[i]<<','
                     <<elapsed<<','<<duration<<','<<scratch[i]<<','<<2*std::size_t(n)*sizeof(Scalar)<<'\n';
        }
    }
    std::cout.flush();
}
}
int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::string name;
    int n;
    std::uint32_t seed;
    while(std::cin>>name>>n>>seed) {
        require(1<=n&&n<=262144,"test size");
        Ints p(n),w(n);
        for(int &u:p) require(bool(std::cin>>u),"bad structure");
        for(int &u:w) require(bool(std::cin>>u),"bad weights");
        compare(name,p,w,seed);
    }
    require(std::cin.eof(),"unexpected fields");
}
