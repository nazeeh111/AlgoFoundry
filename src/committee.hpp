#pragma once
// Exact support of each pending experiment among minimizing algorithms.
// Counts are over one representative per distinct vector of ordered
// pairs, and all legal single cuts. A cut has two independent actions.
// No prices or training examples are supplied to this class.
#include <algorithm>
#include <array>
#include <cstdint>
#include <istream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <vector>

namespace committee {
using Count=std::int64_t;
using Mask=std::uint32_t;
constexpr int N=16,F=26,unit=10000;
using Columns=std::array<int,N>;
using Features=std::array<int,F>;
inline void check(bool ok,const char* message) {
    if (!ok) throw std::runtime_error(message);
}
inline int population(Mask x) {
#if defined(__clang__) || defined(__GNUC__)
    return __builtin_popcount(x);
#else
    int v=0;
    for (;x;x&=x-1) ++v;
    return v;
#endif
}
struct Action { Columns a,b; };
struct Candidate { int test; Features x; };
struct State {
    int loss,cut,left,right;
    Count total,near;
    std::vector<Candidate> offers;
};

struct Input {
    int n=0,tests=0;
    std::vector<Action> actions;
    std::vector<Mask> sides;
    std::vector<Features> fixed;
    std::vector<int> rank;
    void read(std::istream& in) {
        int a=0,z=0;
        in>>n>>tests>>a>>z;
        check(in && n>=1 && n<=N && tests>=2*n && tests<=65535 &&
              a>0 && a<=16384 && z>=0 && z<=4*(n-1),"shape");
        Mask full=(Mask(1)<<n)-1;
        actions.resize(a);
        sides.resize(z);
        fixed.resize(tests);
        rank.resize(tests);
        std::vector<bool> seen(tests);
        for (int j=0;j<tests;++j) {
            in>>rank[j];
            check(in && rank[j]>=0 && rank[j]<tests && !seen[rank[j]],"tie order");
            seen[rank[j]]=true;
            for (int k=0;k<16;++k) {
                in>>fixed[j][k];
                check(in && 0<=fixed[j][k] && fixed[j][k]<=unit,"feature");
            }
        }
        std::vector<int> owner(tests,-1);
        for (auto& g:actions) {
            for (int i=0;i<n;++i) {
                in>>g.a[i]>>g.b[i];
                check(in && g.a[i]!=g.b[i],"action");
                for (int u:{g.a[i],g.b[i]}) {
                    check(u>=0 && u<tests && (owner[u]<0 || owner[u]==i),"action domain");
                    owner[u]=i;
                }
            }
        }
        for (auto& s:sides) {
            in>>s;
            check(in && s>0 && s<full,"split");
        }
    }
    int width() const { return int(actions.size()); }
    // D is the set of disclosed failures. The only working memory that
    // varies between states is local. The returned offer list can
    // include successes paid earlier, to be masked by the caller.
    State compute(const std::vector<int>& D,bool support=true) const {
        const int m=width(),s=int(sides.size());
        const Mask full=(Mask(1)<<n)-1;
        std::vector<unsigned char> failed(tests);
        for (int x:D) {
            check(x>=0 && x<tests && !failed[x],"bad failure");
            failed[x]=1;
        }
        std::vector<Mask> once(m),twice(m);
        std::vector<int> whole(m);
        for (int j=0;j<m;++j) {
            const auto& h=actions[j];
            for (int i=0;i<n;++i) {
                bool first=failed[h.a[i]];
                once[j]|=Mask(first)<<i;
                twice[j]|=Mask(first && failed[h.b[i]])<<i;
            }
            whole[j]=population(once[j])+population(twice[j]);
        }
        auto best=[](auto& vals){return int(std::min_element(vals.begin(),vals.end())-vals.begin());};
        int constant=best(whole);
        State out{whole[constant],-1,constant,constant,0,0,{}};
        // Store minima and multiplicities by side. The second occupied
        // loss level need not be one away, so count precisely min+1.
        struct Level {
            int loss=3*N,arg=-1;
            Count low=0,second=0;
            void add(int v,int j) {
                if (v<loss) {
                    second=(v+1==loss ? low:0);
                    arg=j;low=1;loss=v;
                } else if (v==loss) ++low;
                else if (v==loss+1) ++second;
            }
        };
        std::vector<Level> low(s),high(s);
        std::vector<unsigned char> left(std::size_t(s)*m);
        for (int u=0;u<s;++u) {
            for (int j=0;j<m;++j) {
                auto mask=sides[u];
                int x=population(once[j]&mask)+population(twice[j]&mask);
                left[u*m+j]=static_cast<unsigned char>(x);
                low[u].add(x,j);
                high[u].add(whole[j]-x,j);
            }
            int value=low[u].loss+high[u].loss;
            if (value<out.loss) {
                out.loss=value; out.cut=u; out.left=low[u].arg; out.right=high[u].arg;
            }
        }
        Columns current{};
        current.fill(-1);
        for (int i=0;i<n;++i) {
            const auto& h=actions[out.cut<0 || ((sides[out.cut]>>i)&1) ? out.left:out.right];
            int j=failed[h.a[i]] ? h.b[i]:h.a[i];
            if (failed[j]) continue;
            current[i]=j;
            Candidate c{j,fixed[j]};
            c.x[22]=unit*int(failed[h.a[i]]);
            c.x[23]=unit*int(j==h.a[i] && failed[h.b[i]]);
            out.offers.push_back(c);
        }
        if (!support || out.offers.empty()) return out;

        // Each (action,side) contributes the count of compatible
        // choices on the other side. Counts with score optimum+1
        // distinguish nearly optimal actions. Identical domain cuts
        // contribute separately, as specified in the hypothesis space.
        std::vector<Mask> hit(m);
        for (int j=0;j<m;++j) {
            const auto& h=actions[j];
            for (int i=0;i<n;++i) {
                int x=failed[h.a[i]] ? h.b[i]:h.a[i];
                if (x==current[i]) hit[j]|=Mask(1)<<i;
            }
        }
        using Totals=std::array<Count,N>;
        Totals at{},next{},retry{},both{};
        auto collect=[&](int j,Mask rows,Count k0,Count k1) {
            Mask bits=hit[j]&rows;
            while (bits) {
                int i=population((bits&-bits)-1);
                at[i]+=k0;
                next[i]+=k1;
                if ((once[j]>>i)&1) retry[i]+=k0;
                else if (failed[actions[j].b[i]]) both[i]+=k0;
                bits&=bits-1;
            }
        };
        for (int j=0;j<m;++j) {
            int d=whole[j]-out.loss;
            if (d>1) continue;
            out.total+=d==0;
            out.near+=d==1;
            collect(j,full,d==0,d==1);
        }
        for (int u=0;u<s;++u) {
            auto l=low[u],r=high[u];
            int gap=l.loss+r.loss-out.loss;
            if (gap>1) continue;
            if (gap==0) {
                out.total+=l.low*r.low;
                out.near+=l.second*r.low+l.low*r.second;
            } else out.near+=l.low*r.low;
            for (int j=0;j<m;++j) {
                int a=left[u*m+j],b=whole[j]-a;
                int p=a+r.loss-out.loss,q=b+l.loss-out.loss;
                if (p<=1) collect(j,sides[u],p ? 0:r.low,p ? r.low:r.second);
                if (q<=1) collect(j,full^sides[u],q ? 0:l.low,q ? l.low:l.second);
            }
        }
        auto scaled=[](Count p,Count q){
            check(q>0 && 0<=p && p<=q,"support outside unit interval");
            return int(unit*p/q);
        };
        int k=0;
        for (int i=0;i<n;++i) if (current[i]>=0) {
            auto& x=out.offers[k++].x;
            auto a=at[i],b=next[i];
            check(a>0,"current optimizer missing from support");
            x[16]=scaled(a,out.total);
            x[17]=scaled(a+b,out.total+out.near);
            x[18]=unit*int(a==out.total);
            x[19]=scaled(retry[i],a);
            x[20]=scaled(both[i],a);
            x[21]=unit-std::abs(2*x[16]-unit);
            x[24]=unit-std::abs(2*x[17]-unit);
            x[25]=unit*int(both[i]==out.total && b==out.near);
        }
        return out;
    }
};
} // namespace committee
