// Exhaust all reachable states and test whole partitions independently.
#include "../src/rice_tile.hpp"
#include <algorithm>
#include <array>
#include <iostream>
#include <memory>
#include <random>
#include <stdexcept>
#include <vector>
using namespace std;
using namespace rice;

void check(bool ok) {
    if (!ok) throw runtime_error("packed state disagreement");
}

template<unsigned B,bool Mixed=false>
struct Proof {
    Tile<B,Mixed> table;
    vector<unsigned char> seen=vector<unsigned char>(1u<<B);
    unsigned count=0;
    void all(unsigned k,unsigned i,unsigned remaining,unsigned price,uint64_t lanes) {
        if (i==8 || i+k==16) {
            if (k>0 && !price) return;
            unsigned id=table.pack(k,lanes);
            check(id<(1u<<B) && !seen[id]);
            seen[id]=1;
            array<unsigned char,5> stored{42,0,0,0,93};
            table.store(stored.data()+1,id);
            check(stored.front()==42 && stored.back()==93 && table.load(stored.data()+1)==id);
            check(table.digits(id)==lanes);
            check(table.finish(id)==Choice{k,64*(k+1)+price});
            check(table.join(id,0)==id && table.join(0,id)==id);
            ++count;
            return;
        }
        unsigned cost=i==0 ? 1:1u<<(i-1);
        for (unsigned v=0;v<=remaining/cost;++v)
            all(k,i+1,remaining-cost*v,price+(v<<i),lanes|(uint64_t(v)<<(i*8)));
    }
    void run() {
        // Regression: with a reversed multiplier but unreversed
        // inputs the lower coefficients can carry into the answer.
        unsigned high=table.pack(0,64);
        check(table.finish(high)==Choice{0,128});
        check(table.join(0,high)==high);
        for (unsigned k=0;k<16;++k) all(k,0,64,0,0);
        check(count==4340110);
        cout<<B<<" bits, "<<sizeof(table)<<" bytes, "<<count<<" distinct states"<<endl;
        for (unsigned v=0;v<=65535;++v) {
            unsigned id=table.one(uint16_t(v));
            unsigned k=0;
            while (((v>>k)+1)/2>64) ++k;
            check(seen[id] && table.finish(id)==Choice{k,64*(k+1)+(v>>k)});
        }

        mt19937_64 rng(93513127);
        for (unsigned r=0;r<65536;++r) {
            array<unsigned,16> costs{};
            array<unsigned,64> keys{};
            unsigned a=0;
            for (unsigned t=0;t<64;++t) {
                unsigned v=(r%8==0) ? r : unsigned(rng()) & ((1u<<(1+(r/16)%16))-1);
                if (r%8==1 && t<63) v=0;
                if (r%8==2) v=(t==0 ? r:65535);
                if (r%8==3) v=(t%2 ? 1:0);
                if (r%8==4) v=2u<<min(r/8%16,14u);
                for (unsigned j=0;j<16;++j) costs[j]+=j+1+(v>>j);
                keys[t]=table.one(uint16_t(v));
                a=table.join(a,keys[t]);
                check(seen[a]);
            }
            for (unsigned n=64;n>1;--n) {
                swap(keys[rng()%n],keys[n-1]);
                unsigned pick=unsigned(rng()%(n-1));
                keys[pick]=table.join(keys[n-1],keys[pick]);
            }
            unsigned k=unsigned(min_element(costs.begin(),costs.end())-costs.begin());
            check(keys[0]==a && table.finish(a)==Choice{k,costs[k]});
        }
        cout<<"65536 letters and 65536 merge trees"<<endl;
    }
};

int main() {
    make_unique<Proof<23>>()->run();
    make_unique<Proof<24>>()->run();
    cout<<"mixed"<<endl;
    make_unique<Proof<23,true>>()->run();
    make_unique<Proof<24,true>>()->run();
    cout<<"OK"<<endl;
}
