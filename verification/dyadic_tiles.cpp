// Independent finite falsification. Group individual occupied cells.
// Allow every greedy tie path. The optimum is exhaustive over exponents.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace {
using std::vector;
using Point=std::pair<int,int>;
using Points=vector<Point>;
using Long=std::int64_t;
void check(bool b) {
    if(!b)throw std::runtime_error("finite check failed");
}

struct Counts {
    Long inputs=0,instances=0,paths=0,strict=0,suboptimal=0;
    Long equality=0,strictFailures=0,maxReads=0;

    void report(const char* label) const {
        std::cout<<label<<" shapes="<<inputs<<" budgets="<<instances<<" paths="<<paths
                 <<" strict="<<strict<<" suboptimal="<<suboptimal
                 <<" strict_suboptimal="<<strictFailures<<" sharp="<<equality
                 <<" max_search_probes="<<maxReads<<std::endl;
    }
};

struct Instance {
    static constexpr int limit=20;
    int h[limit][limit]{};
    struct Outcomes {int lowest=0,highest=0;Long paths=0;bool strict=false;};
    Outcomes paths[limit][limit]{};

    void load(const Points& points,int k) {
        check(!points.empty() && k>=1 && k+1<limit);
        int w=1,z=1;
        for(auto [x,y]:points) {
            w=std::max(w,x+1);
            z=std::max(z,y+1);
        }
        // Count each block once with literal coordinates. Reuse only
        // storage for cell markers across the different quotients.
        vector<int> last(w*z,-1);
        int stamp=0;
        for(int a=0;a<=k+1;++a)for(int b=0;b<=k+1;++b) {
            if((a && (1<<(a-1))>=w) || (b && (1<<(b-1))>=z)) {
                if(a && (1<<(a-1))>=w)h[a][b]=h[a-1][b];
                else h[a][b]=h[a][b-1];
                continue;
            }
            ++stamp;
            int count=0;
            for(auto [x,y]:points) {
                auto& v=last[(x>>a)*z+(y>>b)];
                count+=v!=stamp;
                v=stamp;
            }
            h[a][b]=count;
        }
    }

    std::pair<int,Outcomes> verify(int k,bool lower,Counts& stats) {
        Long B=Long(1)<<k;
        check(h[0][0]<=B);
        int best=h[0][0];
        for(int a=k;a>=0;--a)for(int b=k-a;b>=0;--b) {
            Long area=Long(1)<<(a+b);
            if(h[a][b]*area>B)continue;
            best=std::min(best,h[a][b]);
            int x=h[a+1][b],y=h[a][b+1];
            if(2*area*std::min(x,y)>B) {
                paths[a][b]=Outcomes{h[a][b],h[a][b],1,true};
            } else if(x!=y) {
                paths[a][b]=x<y?paths[a+1][b]:paths[a][b+1];
            } else {
                auto l=paths[a+1][b],r=paths[a][b+1];
                paths[a][b]=Outcomes{std::min(l.lowest,r.lowest),std::max(l.highest,r.highest),
                                     l.paths+r.paths,false};
            }
        }
        int a=0,b=k,score=h[0][0]+1;
        Long reads=0;
        while(a<=k && b>=0) {
            ++reads;
            if((Long(h[a][b])<<(a+b))<=B) {
                score=std::min(score,h[a][b]);++a;
            } else --b;
        }
        check(score==best && reads<=2*k+1);
        auto g=paths[0][0];
        check(g.lowest>=best && g.lowest<=g.highest && g.paths>0);
        Long G=g.highest,J=best;
        if(lower && G>J) {
            check(8*G*G<=B*J*J);
            stats.equality+=8*G*G==B*J*J;
            if(k>=5) {
                Long D=Long(1)<<((k-1)/2);
                check(2*G<=D*J);
                if(g.strict) {
                    Long sub=k%2?2:1;
                    check(2*G*(B/D)<=J*(B-2*sub));
                }
            }
        }
        if(B>=16) {
            check(2*G<=B*J);
            if(g.strict) check(4*G<=(B/2-1)*J);
        }
        ++stats.instances;
        stats.paths+=g.paths;
        stats.strict+=g.strict;
        stats.suboptimal+=G>J;
        stats.strictFailures+=g.strict && G>J;
        stats.maxReads=std::max(stats.maxReads,reads);
        return {best,g};
    }
    void many(const Points& pts,int k,bool lower,Counts& stats) {
        if(pts.empty())return;
        ++stats.inputs;
        load(pts,k);
        for(int j=0;j<=k;++j)
            if((1<<j)>=int(pts.size()))verify(j,lower,stats);
    }
};

void stairs(Instance& z,Counts& stats,Points& pts,int x,int last,int n) {
    if(x==n) {
        z.many(pts,8,true,stats);
        return;
    }
    auto before=pts.size();
    for(int h=0;h<=last;++h) {
        if(h)pts.emplace_back(x,h-1);
        stairs(z,stats,pts,x+1,h,n);
    }
    pts.resize(before);
}

void witnesses(Instance& z) {
    Counts stats;
    for(int bit=2;bit<=7;++bit) {
        int m=1<<bit;
        for(int strict=0;strict<=1;++strict) {
            Points p;
            for(int x=0;x<2*m-1;++x)
                for(int y=0;y<(x==0?2*m-1:(x==2*m-2 && strict?m-3:m-1));++y)
                    p.emplace_back(x,y);
            z.load(p,2*bit+1);
            auto [j,v]=z.verify(2*bit+1,true,stats);
            check(j==2*m && v.highest==m*m-2*strict && v.strict==bool(strict));
            p.clear();
            for(int x=0;x<4*m-1;++x)
                for(int y=0;y<(x==0?2*m-strict:(x<2*m-1?m:m-1));++y)
                    p.emplace_back(x,y);
            z.load(p,2*bit+2);
            auto [u,e]=z.verify(2*bit+2,true,stats);
            check(u==4*m && e.highest==2*m*m-strict && e.strict==bool(strict));
        }
    }
    for(int k=4;k<=14;++k) {
        int B=1<<k,m=B/4;
        Points p;
        for(int y=0;y<B;y+=2)p.emplace_back(0,y);
        z.load(p,k);
        auto [one,v]=z.verify(k,false,stats);
        check(one==1 && v.highest==B/2 && !v.strict);
        p.clear();
        for(int y=0;y<=m-2;++y) {
            p.emplace_back(0,y);
            p.emplace_back(1,y);
            if(y%2==0) {p.emplace_back(2,y);p.emplace_back(4,y);}
        }
        z.load(p,k);
        auto [four,u]=z.verify(k,false,stats);
        check(four==4 && u.highest==B/2-1 && u.strict);
    }
    std::cout<<"witnesses staircase=24 arbitrary=22"<<std::endl;
}
} // namespace

int main() {
    Instance z;
    witnesses(z);
    Points p;
    Counts all,lower;
    for(unsigned mask=1;mask<65536;++mask) {
        p.clear();
        for(int j=0;j<16;++j)if((mask>>j)&1)p.emplace_back(j%4,j/4);
        z.many(p,5,false,all);
    }
    check(all.inputs==65535);
    all.report("arbitrary-4x4");
    p.clear();
    stairs(z,lower,p,0,10,10);
    check(lower.inputs==184755 && lower.equality>0 && lower.strictFailures>0);
    lower.report("lower-10x10");
}
