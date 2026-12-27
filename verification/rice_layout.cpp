// Verify the mixed radix optimum independently. Read columns in reverse,
// pruning by the inevitable cost of even a partial rectangular cover.
// Evaluate via a product of two generating functions split in the middle.
// Enumerate every 2-way mask, explicitly recording every table-size tie.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>
using namespace std;

using U=uint64_t;
constexpr unsigned n=64,m=8;
constexpr array<U,m> w={1,1,2,4,8,16,32,64};
using Plan=array<U,m>;
using Row=array<U,n+1>;

// Exact numbers of vectors of each weight. Each new digit runs in
// order of its remainder classes instead of using the producer's scan.
Row hist(const Plan& a,unsigned left,unsigned end) {
    Row old{};
    old[0]=1;
    for (unsigned j=left;j<end;++j) {
        unsigned d=unsigned(w[j]*a[j]);
        if (d>n) continue;
        for (unsigned first=0;first<d;++first) {
            U acc=0;
            for (unsigned t=first;t<=n;t+=d) {
                acc+=old[t];
                old[t]=acc;
            }
        }
    }
    return old;
}
U count_plan(const Plan& a) {
    auto p=hist(a,0,4),q=hist(a,4,m);
    U value=0,partial=0;
    for (unsigned i=0;i<=n;++i) {
        partial+=q[i];
        value+=p[n-i]*partial;
    }
    return value;
}

struct Sweep {
    Plan r{1,1,1,1,1,1,1,1};
    U nodes=0,complete=0,best=~U(0),bytes=~U(0),dyadic=~U(0);
    vector<Plan> winners;
    struct Design { Plan p; U a,b; unsigned mask; };
    vector<Design> full;
    void consider(U h) {
        ++complete;
        if (h<best) {
            best=h;
            winners.clear();
        }
        if (h==best) winners.push_back(r);
        if (all_of(r.begin(),r.end(),[](U x){return (x&(x-1))==0;}))
            dyadic=min(h,dyadic);
        if (h*8>=bytes) return;
        U minimum=~U(0),a=0,b=0;
        unsigned index=0;
        for (unsigned mask=1;mask<128;++mask) {
            U x=1,y=1;
            for (unsigned i=0;i<8;++i) (mask>>i&1 ? x:y)*=1+n/(w[i]*r[i]);
            if (x+y<minimum) { minimum=x+y;index=mask;a=x;b=y; }
        }
        U storage=h*8+(h<65537?2:4)*minimum;
        if (storage<bytes) {
            bytes=storage;
            full.clear();
        }
        if (storage==bytes) full.push_back({r,a,b,index});
    }

    void enumerate(unsigned k,U v,U slots) {
        for (U u=1;u<=1+n/w[k];++u) {
            ++nodes;
            r[k]=u;
            U volume=v*u;
            if (volume>slots) continue;
            U h=count_plan(r);
            if (h>slots/volume) continue;
            if (k) enumerate(k-1,volume,slots);
            else consider(h);
        }
        r[k]=1;
    }

    void report(unsigned bits) {
        enumerate(m-1,1,1ULL<<bits);
        cout<<bits<<" "<<nodes<<" "<<complete<<" "<<best<<" "<<dyadic<<" "<<bytes<<endl;
        for (const auto& p:winners) {
            cout<<"min";
            for (auto x:p) cout<<" "<<x;
            cout<<endl;
        }
        for (const auto& p:full) {
            cout<<"table";
            for (auto x:p.p) cout<<" "<<x;
            cout<<" "<<p.mask<<" "<<p.a<<" "<<p.b<<endl;
        }
    }
};
int main() {
    for (unsigned b:{19,20}) Sweep{}.report(b);
    cout<<"OK"<<endl;
}
