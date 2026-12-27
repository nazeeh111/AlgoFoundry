// Exercise three native summaries against direct evaluation. No language-model weights.
#include "../src/rice_rank.hpp"
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <random>
#include <vector>
using namespace rice;
using namespace std;

void check(bool ok) {
    if (!ok) throw runtime_error("inconsistent states");
}

template<class T> Choice gold(const vector<T>& words) {
    Choice chosen{0,1000000};
    for (unsigned j=0;j<8*sizeof(T);++j) {
        uint64_t cost=words.size()*(j+1);
        for (T x:words) {
            uint64_t q=x>>j;
            if (q>=chosen.bits || cost>=chosen.bits) { cost=chosen.bits; break; }
            cost+=q;
        }
        if (cost<chosen.bits) chosen={j,unsigned(cost)};
    }
    return chosen;
}

template<class M,class T> void test(const vector<T>& row,Choice answer) {
    auto n=unsigned(row.size());
    typename M::State left=0,right=0,linear=0;
    for (unsigned i=0;i<n;++i) {
        auto x=M::one(row[i],n);
        linear=M::join(linear,x,n);
        if (i%2==0) left=M::join(x,left,n);
        else right=M::join(right,x,n);
    }
    check(linear==M::join(right,left,n));
    check(M::finish(linear,n)==answer);
}

template<unsigned N> void ranked(mt19937_64& rng,unsigned tries,bool exhaustive) {
    Ranked<N> r;
    unsigned width=0,peak=0;
    uint64_t states=0;
    for (unsigned t=0;t<=N;++t) {
        const auto size=r.width(t);
        states+=size;
        if (size>width) {width=size;peak=t;}
        if (exhaustive) {
            for (unsigned id=0;id<size;++id) check(r.pack(t,id)==id);
            if (N==64) cerr<<"checked layer "<<t<<", "<<states<<" states"<<endl;
        } else {
            for (unsigned rep=0;rep<150;++rep) {
                unsigned id=rep==0 ? 0 : rep==1 ? size-1 : rng()%size;
                check(r.pack(t,id)==id);
            }
        }
    }
    if (N==64) check(width==3988872 && peak==32);
    cout<<"ranked n="<<N<<" width="<<width<<" peak="<<peak<<" total="<<states
        <<" bytes="<<sizeof(r)<<" exhaustive="<<exhaustive<<endl;
    for (unsigned rep=0;rep<tries;++rep) {
        vector<uint16_t> words;
        unsigned k=rng()%17;
        auto m=rng()%17;
        uint32_t linear=0;
        vector<pair<unsigned,uint32_t>> pool;
        for (unsigned i=0;i<N;++i) {
            uint16_t w=(k<16 && rng()%3 && rep%7) ? uint16_t(rng()>>(48+k)) : 0;
            if (rep%3==0 && i==N-1) w=65535;
            if (rep%7==1) w=uint16_t((1u<<m)-1);
            words.push_back(w);
            uint32_t code=r.one(w);
            linear=r.join(i,linear,1,code);
            pool.emplace_back(1,code);
        }
        while (pool.size()>1) {
            auto item=pool.back();pool.pop_back();
            auto& other=pool[rng()%pool.size()];
            auto z=r.join(item.first,item.second,other.first,other.second);
            other={item.first+other.first,z};
        }
        const auto exact=gold(words);
        check(linear==pool.front().second && r.finish(linear)==exact);
        test<Word>(words,exact);
        test<Half>(words,exact);
    }
}

int main(int argc,char** argv) {
    const bool full=argc==2 && string(argv[1])=="full";
    check(argc==1 || full);
    mt19937_64 rng(45712481);
    for (uint32_t x=0;x<65536;++x) {
        vector<uint16_t> row{uint16_t(x)};
        Choice exact=gold(row);
        test<Half>(row,exact);test<Word>(row,exact);
    }
    for (unsigned n=1;n<=64;++n) {
        for (unsigned trial=0;trial<(full ? 4096u:128u);++trial) {
            vector<uint16_t> row;
            vector<uint64_t> wide;
            unsigned scale=rng()%16,d=rng()%64;
            for (unsigned i=0;i<n;++i) {
                auto v=rng();
                if (trial%8==0) v=0;
                if (trial%8==1) v=uint64_t(1)<<d;
                if (trial%8==2) v=~uint64_t(0);
                if (trial%8==3) v=i==n-1 ? ~uint64_t(0):0;
                row.push_back(uint16_t(v)>>scale);
                wide.push_back(trial%2 ? v:v>>d);
            }
            auto exact=gold(row);
            test<Word>(row,exact);
            test<Half>(row,exact);
            test<Word>(wide,gold(wide));
        }
    }
    cout<<"word states verified, table bytes "<<Word::table_bytes<<" and "<<Half::table_bytes<<endl;
    ranked<1>(rng,256,true);
    ranked<3>(rng,256,true);
    ranked<16>(rng,256,true);
    ranked<64>(rng,full ? 10000:512,full);
    cout<<"OK"<<endl;
}
