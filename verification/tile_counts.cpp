// Independent verifier. Count exact shell sizes by multiplying truncated
// series, and traverse the dyadic grid in the *reverse* coordinate order.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <set>
#include <string>
#include <utility>
#include <vector>

namespace {
using U=std::uint64_t;
using Steps=std::vector<int>;
void check(bool yes) {
    if(!yes)throw std::runtime_error("invalid tile proof input");
}

struct Oracle {
    std::string family;
    int n=0,d=0,extra=0;
    Steps weights;
    bool multiply=false;
    U slots=0,certificates=0;
    std::pair<U,Steps> best;
    // Reconstruct the *production* charge set from the feasible nodes
    // of the reverse traversal. A child belongs exactly when the last
    // non-unit axis of its parent does not exceed the axis just doubled.
    std::set<Steps> charged;

    int scalar(int w,int k) const {
        if(family=="cross")return 1+w*k;
        if(family=="ball")return w*k*k;
        if(family=="rotor")return w*(k*k+k)/2;
        return w*k;
    }

    U count(const Steps& r) const {
        std::vector<U> table(n+1);
        table[int(multiply)]=1;
        for(int i=d-1;i>=0;--i) {
            std::vector<U> next(n+1);
            for(int b=int(multiply);b<=n;++b)if(table[b]) {
                for(int k=0;;k+=r[i]) {
                    int term=scalar(weights[i],k);
                    if(term>n)break;
                    int j=multiply?b*term:b+term;
                    if(j>n)break;
                    check(std::numeric_limits<U>::max()-next[j]>=table[b]);
                    next[j]+=table[b];
                }
            }
            table.swap(next);
        }
        U sum=0;
        for(auto k:table) {
            check(std::numeric_limits<U>::max()-sum>=k);
            sum+=k;
        }
        return sum;
    }

    void dyadic(Steps& r,int max_axis,U tile) {
        auto h=count(r);
        ++certificates;
        if(h>slots/tile)return;
        best=std::min(best,std::make_pair(h,r));
        int start=0;
        for (int j=0;j<d;++j)if(r[j]>1)start=j;
        for (int j=start;j<d;++j)if(scalar(weights[j],r[j])<=n) {
            Steps q=r;
            q[j]*=2;
            charged.insert(q);
        }
        for(int i=max_axis;i>=0;--i)if(scalar(weights[i],r[i])<=n) {
            r[i]*=2;
            dyadic(r,i,2*tile);
            r[i]/=2;
        }
    }

    void verify() {
        int k;
        std::cin>>family>>n>>d>>extra>>k;
        check(std::cin && n>=2 && n<=300 && d>=1 && d<=9 && (extra==0 || extra==1)
              && k>=1 && k<10000);
        multiply=family=="cross";
        check(multiply || family=="line" || family=="ball" || family=="rotor");
        weights.resize(d);
        for(int& w:weights) {
            std::cin>>w;
            check(std::cin && w>0 && w<n);
        }
        Steps r(d,1);
        U volume=count(r);
        check(volume && volume<(U(1)<<59));
        slots=1;
        while(slots<volume)slots*=2;
        slots<<=extra;
        best=std::make_pair(volume,r);
        charged.insert(r);
        dyadic(r,d-1,1);
        std::cout<<volume<<" "<<slots<<" "<<certificates<<" "<<best.first;
        for(int x:best.second)std::cout<<" "<<x;
        for(int j=0;j<k;++j) {
            for(int& x:r) {
                std::cin>>x;
                check(std::cin && x>=1 && x<=n+1);
            }
            charged.insert(r);
            std::cout<<" "<<count(r);
        }
        std::cout<<" "<<charged.size()<<"\n";
    }
};
} // namespace

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int tasks;
    std::cin>>tasks;
    check(std::cin && tasks>0 && tasks<=1024);
    for(int i=0;i<tasks;++i)Oracle{}.verify();
    std::string extra;
    check(!(std::cin>>extra));
}
