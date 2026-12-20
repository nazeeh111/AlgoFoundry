// Independent edit audit. Read published decisions with the full candidate
// table and metrics. Test the chosen pair against every eligible replacement.
// The Python front end bounds all products before submitting a case.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>
using Int=std::int64_t;
using Vec=std::vector<Int>;
using Table=std::vector<Vec>;

void demand(bool ok) {
    if (!ok) throw std::logic_error("edit verification failed");
}

Int scalar() {
    Int v=0;
    std::cin.read(reinterpret_cast<char*>(&v),sizeof(v));
    demand(std::cin.good());
    return v;
}

Vec read(int n) {
    Vec v(n);
    std::cin.read(reinterpret_cast<char*>(v.data()),n*sizeof(Int));
    demand(std::cin.good());
    return v;
}

Int inner(const Vec& a,const Vec& b) {
    Int z=0;
    for (unsigned j=0;j<a.size();++j) z+=a[j]*b[j];
    return z;
}

struct Metric {
    Table linear,quadratic;
    Vec half;
    bool prepared=false;
    void setup(const Table& values) {
        if (prepared) return;
        int d=int(linear.size());
        half.resize(values.size());
        for (unsigned id=0;id<values.size();++id) {
            Int t=0;
            for (int j=0;j<d;++j)
                t+=values[id][j]*inner(values[id],quadratic[j]);
            half[id]=t;
        }
        prepared=true;
    }
};

int main() {
    std::ios::sync_with_stdio(false);
    int p=int(scalar()),count=int(scalar());
    demand(p>=7 && p<=67 && count>=1 && count<=80);
    int d=p/2-1,options=p*p;
    Table values;
    for (int i=0;i<options;++i) values.push_back(read(d));
    Vec offset=read(d);
    Int total=0,edits=0;
    for (int m=0;m<count;++m) {
        int n=int(scalar());
        demand(n>0 && n<=12);
        std::vector<Metric> metrics(n);
        for (auto& cost : metrics) {
            for (int j=0;j<d;++j) cost.linear.push_back(read(d));
            for (int j=0;j<d;++j) cost.quadratic.push_back(read(d));
            for (int i=0;i<d;++i) for (int j=0;j<d;++j)
                demand(cost.quadratic[i][j]==cost.quadratic[j][i]);
        }
        for (int trial=0;trial<6;++trial) {
            Vec loc=read(p);
            for (int j=0;j<p;++j) {
                demand(loc[j]>=0 && loc[j]<p);
                loc[j]+=j*p;
            }
            int steps=int(scalar());
            demand(steps>=0 && steps<=3*p);
            Vec locked(p,-1);
            for (int t=0;t<steps;++t) {
                int chosen=int(scalar()),expected=int(scalar()),action=int(scalar());
                bool kick=scalar()!=0;
                Int mul=scalar(),plus=scalar(),duration=scalar();
                demand(chosen>=p && chosen<options && action>=0 && action<n &&
                       mul>0 && mul<options && mul%p!=0 && plus>=0 && plus<options);
                auto& cost=metrics[action];
                cost.setup(values);
                Vec x=offset;
                for (Int a:loc)
                    for (int j=0;j<d;++j) x[j]+=values[a][j];
                Vec lin(d),delta(d);
                for (int j=0;j<d;++j) lin[j]=inner(cost.linear[j],x);
                // Score = v^T B v + 2(x^T A-u^T B)v
                //         - 2 x^T A u + u^T B u.  Here u is current and v is proposed.
                int best=-1,legal=0;
                Int minimum=0,rank=-1;
                bool terminal=false;
                for (int a=1;a<p;++a) {
                    const int current=int(loc[a]);
                    const Vec& u=values[current];
                    const Int constant=cost.half[current]-2*inner(lin,u);
                    for (int j=0;j<d;++j) delta[j]=2*(lin[j]-inner(cost.quadratic[j],u));
                    for (int id=p*a;id<p*(a+1);++id) {
                        if (id==current) continue;
                        ++total;
                        const auto& v=values[id];
                        if (v==u) continue;
                        bool final=true;
                        for (int j=0;j<d;++j)
                            if (x[j]+v[j]!=u[j]) {final=false; break;}
                        if (locked[a]>=t && !final) continue;
                        ++legal;
                        const Int value=kick||final ? 0 : cost.half[id]+inner(delta,v)+constant;
                        const Int key=(id*mul+plus)%options;
                        if (best<0 || (final && !terminal) ||
                            (final==terminal && (value<minimum || (value==minimum && key>rank)))) {
                            best=id; rank=key; minimum=value; terminal=final;
                        }
                    }
                }
                demand(best==chosen && legal==expected);
                loc[best/p]=best;
                locked[best/p]=t+duration;
                ++edits;
            }
        }
    }
    demand(std::cin.peek()==std::char_traits<char>::eof());
    std::cout<<edits<<" "<<total<<"\n";
}
