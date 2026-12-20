// Exhaustive verifier for a checked triangular chart. Depth first, no model.
// The Python verifier separately checks the domain, moments and unimodularity.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>

using I = __int128_t;
using Small = std::int64_t;
using Row = std::array<I,40>;
using Stats = std::array<Small,4>;

void require(bool ok) {
    if (!ok) throw std::runtime_error("invalid chart or range");
}
I absolute(I x) { return x<0 ? -x : x; }
Small narrow(I x) {
    require(absolute(x)<(I(1)<<62));
    return Small(x);
}
I floor_ratio(I a, I b) {
    require(b>0);
    return a/b - (a%b<0);
}

struct Census {
    int graph{},r{},n{};
    Small mass{};
    I limit{},epsilon{};
    Row off{},edge{};
    std::array<Row,7> col{};
    std::array<std::vector<Stats>,7> nodes;
    std::vector<std::vector<Small>> programs;
    Small leaves=0;
    void read() {
        std::cin>>graph>>r>>n>>mass;
        require((graph==0 || graph==1) && r>0 && r<=30 && n>0 && n<=7
                && mass>0 && mass<=(1<<25));
        auto load=[&](Row& row) {
            for (int i=0;i<r+n+2;++i) {
                Small v=0;
                std::cin>>v;
                require(std::cin.good());
                row[i]=narrow(v);
            }
        };
        load(off);
        limit=mass*(graph?r:1);
        epsilon=1;
        for (int j=0;j<n;++j) {
            edge[j]=(j?edge[j-1]*r:mass);
            load(col[j]);
        }
        for (int i=0;i<=r;++i) epsilon+=2*r*absolute(col[n-1][n+i]);
        require(epsilon<(I(1)<<43));
    }
    // Exact value times q at t + direction/q. q is chosen large enough
    // that no nonzero integral coordinate or unequal budget can cross.
    I value(const Row& a, I t, I q=1, int direction=0) const {
        I p=0,w=0;
        for (int i=0;i<=r;++i) {
            I b=col[n-1][n+i];
            I u=absolute(q*narrow(a[n+i]+t*b)+direction*b);
            p+=u;
            w+=i*u;
        }
        return graph?2*std::max(w,r*p-w):p;
    }
    Small probes(const Row& a, I lo, I hi) const {
        Small calls=0;
        for (int direction : {1,-1}) {
            while (lo<=hi) {
                I& t=direction==1?lo:hi;
                I f=value(a,t);
                ++calls;
                if (f<=limit) break;
                I decrease=epsilon*f-value(a,t,epsilon,direction);
                if (decrease<=0) return calls;
                t+=direction*((f-limit+decrease-1)/decrease);
            }
        }
        return calls;
    }
    void walk(int j,const Row& a,bool sign_chosen) {
        I b=col[j][j];
        I first=-floor_ratio(edge[j]+a[j],b);
        I last=floor_ratio(edge[j]-a[j],b);
        if (graph && !sign_chosen && first<0) first=0;
        I count=std::max(I(0),last-first+1);
        require(count<=30000000 && nodes[j].size()<=300000);
        narrow(first);
        narrow(last);
        Small id=Small(nodes[j].size());
        nodes[j].push_back({narrow(count),j?narrow(a[j-1]):0,0,0});
        if (j==n-1) {
            nodes[j].back()[3]=probes(a,first,last);
            for (I t=first;t<=last;++t) {
                require(++leaves<=30000000);
                if (value(a,t)>limit) continue;
                ++nodes[j].back()[2];
                if (graph && !narrow(a[n+r+1]+t*col[j][n+r+1])) continue;
                std::vector<Small> item{id};
                for (int i=0;i<=r;++i) item.push_back(narrow(a[n+i]+t*col[j][n+i]));
                programs.push_back(item);
            }
        } else {
            for (I t=first;t<=last;++t) {
                Row next{};
                for (int i=j;i<n+r+2;++i) next[i]=narrow(a[i]+t*col[j][i]);
                walk(j+1,next,sign_chosen || t!=0);
            }
        }
    }
    void emit() const {
        for (int j=0;j<n;++j) {
            for (const auto& rec : nodes[j])
                for (Small value : rec) std::cout<<value<<" ";
            std::cout<<"\n";
        }
        for (const auto& rec : programs) {
            for (Small value : rec) std::cout<<value<<" ";
            std::cout<<"\n";
        }
    }
};
int main() {
    std::ios::sync_with_stdio(false);
    Census c;
    c.read();
    c.walk(0,c.off,false);
    c.emit();
}
