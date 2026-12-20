// Independent exhaustive checks. No exchange rules or section pruning.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>

using I=std::int64_t;
using Row=std::array<I,25>;
using Wide=__int128_t;

void demand(bool ok) { if (!ok) throw std::logic_error("unsupported audit input"); }
I magnitude(I x) { return x<0?-x:x; }

struct Exhaustive {
    int k,r,n;
    I cap,gain,budget;
    I node_sets=0,leaves=0,solutions=0;
    std::vector<int> excluded;
    Row binomial{},lo{},hi{};
    std::array<Row,7> column{};
    Row root{};

    void supports(int i) {
        if (int(excluded.size())==n) {
            ++node_sets;
            Wide total=0;
            for (int j=0;j<=r;++j) {
                Wide term=binomial[j];
                for (int b:excluded) term*=magnitude(b-j);
                total+=term;
                if (total>cap) return;
            }
            std::cout<<"S";
            for (int j=0;j<=r;++j)
                if (std::find(excluded.begin(),excluded.end(),j)==excluded.end())
                    std::cout<<" "<<j;
            std::cout<<"\n";
            return;
        }
        for (int a=i;a<=r+1-n+int(excluded.size());++a) {
            excluded.push_back(a);
            supports(a+1);
            excluded.pop_back();
        }
    }
    void enumerate(int j,const Row& a) {
        if (j==n-1) {
            const Row& v=column[j];
            for (I t=lo[j];t<=hi[j];++t) {
                I cost=0;
                for (int i=0;i<=r;++i) {
                    cost+=magnitude(a[i]+t*v[i]);
                    if (cost>budget) break;
                }
                ++leaves;
                solutions+=cost<=budget;
            }
            return;
        }
        for (I t=lo[j];t<=hi[j];++t) {
            Row next{};
            for (int i=0;i<=r;++i) next[i]=a[i]+t*column[j][i];
            enumerate(j+1,next);
        }
    }
    static Row power(int d) {
        Row v{}; v[0]=1;
        for (int j=0;j<d;++j)
            for (int i=j+1;i>0;--i) v[i]-=v[i-1];
        return v;
    }
    void run() {
        std::cin>>k>>r>>cap>>gain>>budget;
        n=r-k;
        demand(std::cin.good() && k>=1 && r<=24 && n>=1 && n<=7 && cap>0 &&
               gain>0 && gain<=(1LL<<21) && budget>0 && budget<(1LL<<50));
        I count=1;
        for (int j=0;j<n;++j) {
            std::cin>>lo[j]>>hi[j];
            demand(std::cin.good() && lo[j]>=-(1LL<<25) && lo[j]<(1LL<<25) &&
                   hi[j]>=-(1LL<<25) && hi[j]<(1LL<<25));
            count*=std::max(I(0),hi[j]-lo[j]+1);
            demand(count<=500000000);
        }
        for (int i=0;i<=r;++i)
            binomial[i]=i==0?1:binomial[i-1]*(r-i+1)/i;
        supports(0);
        root=power(k);
        for (I& v:root) v*=gain;
        for (int j=0;j<n;++j) {
            Row v=power(k+1);
            for (int s=0;s<j;++s)
                for (int i=r;i>0;--i) v[i]+=v[i-1];
            column[j]=v;
        }
        for (int i=0;i<=r;++i) {
            Wide worst=magnitude(root[i]);
            for (int j=0;j<n;++j)
                worst+=Wide(magnitude(column[j][i]))*std::max(magnitude(lo[j]),magnitude(hi[j]));
            demand(worst*(r+1)<(I(1)<<62));
        }
        if (count) enumerate(0,root);
        demand(count==leaves);
        std::cout<<"COUNT "<<node_sets<<" "<<leaves<<" "<<solutions<<"\n";
    }
};

int main() {
    Exhaustive q;
    q.run();
}
