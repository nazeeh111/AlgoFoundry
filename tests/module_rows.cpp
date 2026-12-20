// A second optimizer for k<=7, valid over every width. Enumerate one
// balanced population at a time. An equal key represents equal moments.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <tuple>
#include <vector>

namespace {
using namespace std;
using Moments=array<int64_t,6>;
struct Row {
    Moments key{};
    int size=0;
};
struct Item {
    int plus,minus;
    Moments value{};
};
struct Enumeration {
    int k,r,limit;
    vector<Item> units;
    vector<Row> rows;
    void visit(int start,int a,int b,Moments sums) {
        // Now fill the smaller residual requirement with endpoints.
        rows.push_back({sums,max(a,b)});
        for(int i=start;i<int(units.size());++i) {
            auto &u=units[i];
            if(a+u.plus>limit || b+u.minus>limit) continue;
            Moments next=sums;
            for(int j=0;j<k-1;++j) next[j]+=u.value[j];
            visit(i,a+u.plus,b+u.minus,next);
        }
    }
    void run() {
        for(int i=1;i<r;++i) {
            int h=gcd(i,r);
            Item u{i/h,(r-i)/h,{}};
            if(max(u.plus,u.minus)>limit) continue;
            int64_t p=i,q=r;
            for(int j=2;j<=k;++j) {
                // Contribution of type i, after filling the endpoints
                // and dividing all compared moments by r.
                u.value[j-2]=(p-q)*u.plus;
                p*=i;
                q*=r;
            }
            units.push_back(u);
        }
        visit(0,0,0,{});
        auto before=[&](const Row &x,const Row &y) {
            for(int j=0;j<k-2;++j) if(x.key[j]!=y.key[j]) return x.key[j]<y.key[j];
            if(x.size!=y.size) return x.size<y.size;
            return x.key[k-2]<y.key[k-2];
        };
        sort(rows.begin(),rows.end(),before);
        int low=limit+1;
        int groups=0;
        size_t first=0;
        for(size_t i=0;i<rows.size();++i) {
            if(!i || !equal(rows[i].key.begin(),rows[i].key.begin()+k-2,rows[first].key.begin())) {
                first=i;
                ++groups;
            }
            if(rows[first].key[k-2]!=rows[i].key[k-2]) low=min(low,rows[i].size);
        }
        cout<<k<<' '<<r<<' '<<limit<<' '<<rows.size()<<' '<<groups<<' '
            <<(low==limit+1?-1:2*r+4*low)<<'\n';
    }
};
}

int main() {
    for(int k=2;k<=7;++k) {
        // A signed binomial direction at width k gives this upper bound.
        const int ceiling=2*k+(1<<k);
        for(int r=k;r<=(ceiling/2-k);++r) {
            Enumeration a{k,r,(ceiling-2*r)/4,{},{}};
            a.run();
        }
    }
}
