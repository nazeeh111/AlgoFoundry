// Test all lengths, arbitrary fragmentations, and carry boundaries.
#include "../src/rice_chunk.hpp"
#include <iostream>
#include <random>
#include <stdexcept>
#include <utility>
using namespace std;
using namespace rice;

struct Stats {
    size_t symbols=0,fragments=0,blocks=0,cases=0;
};
void check(bool ok) {
    if (!ok) throw runtime_error("bad fragment or result");
}

template<unsigned N>
void verify(mt19937_64& rng, Stats& stats) {
    for (unsigned r=0;r<1024;++r) {
        array<uint16_t,N> v{};
        unsigned power=(r/8)%16;
        for (auto& x:v) {
            switch (r%8) {
                case 0:x=0;break;
                case 1:x=65535;break;
                case 2:x=(1u<<power)-1;break;
                case 3:x=(1u<<power);break;
                case 4:x=(1u<<power)+1;break;
                case 5:x=uint16_t(rng()>>power);break;
                case 6:x=uint16_t(rng()%2 ? rng():0);break;
                default:x=uint16_t(rng());
            }
        }
        if (r%8==0) v[r%N]=uint16_t(1u<<power);
        auto all=Chunk::fold<N>(v.data(),N);
        uint64_t state=0;
        unsigned j=0;
        while (j<N) {
            unsigned stop=j+1+rng()%(N-j);
            auto chunk=Chunk::fold<N>(v.data()+j,stop-j);
            uint64_t one=0;
            for (unsigned i=j;i<stop;++i)
                one=Word::join(one,Word::one(v[i],N),N);
            check(chunk==one);
            state=Word::join(state,chunk,N);
            ++stats.fragments;
            j=stop;
        }
        check(state==all && Chunk::fold<N>(nullptr,0)==0);
        auto result=Word::finish(state,N);
        pair<unsigned,unsigned> expected{~0u,0};
        for (unsigned k=0;k<16;++k) {
            unsigned price=N*(k+1);
            for (auto x:v) price+=x/(1u<<k);
            expected=min(expected,make_pair(price,k));
        }
        check(expected.first==result.bits && expected.second==result.shift);
        ++stats.blocks;
        stats.symbols+=N;
    }
    if constexpr (N>1) verify<N-1>(rng,stats);
}

int main() {
    mt19937_64 rng(80521409);
    Stats stats;
    verify<64>(rng,stats);
    for (unsigned x=0;x<=65535;++x) {
        uint16_t sample=uint16_t(x);
        check(Chunk::fold<64>(&sample,1)==Word::one(sample,64));
        check(Chunk::fold<1>(&sample,1)==Word::one(sample,1));
    }
    // For every possible sum check floor(S/2^k), the lower shift when
    // positive, and attainment by an actual block at both extremes.
    for (unsigned sum=0;sum<=64u*65535;++sum) {
        unsigned k=Chunk::base(sum);
        check(k<=14 && (sum>>k)<=255);
        if (k) check(sum>64*(3*(1u<<(k-1))-1));
        if ((sum&255)<2 || (sum&255)==255) {
            array<uint16_t,64> row{};
            unsigned budget=sum;
            auto equal=uint16_t(sum/64);
            for (int mode=0;mode<2;++mode) {
                uint64_t direct=0;
                for (unsigned i=0;i<64;++i) {
                    if (!mode) {
                        row[i]=uint16_t(min(budget,65535u));
                        budget-=row[i];
                    } else row[i]=uint16_t(equal+(i<sum%64));
                    direct=Word::join(direct,Word::one(row[i],64),64);
                }
                check(Chunk::fold(row.data(),64)==direct);
                ++stats.cases;
            }
        }
    }
    cout<<stats.blocks<<" blocks, "<<stats.symbols<<" symbols, "<<stats.fragments<<" fragments\n"
        <<stats.cases<<" boundary blocks and 4194241 sums"<<endl;
}
