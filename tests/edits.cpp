// Independent subset search and direct LCA walk. No production matching solver.
#include "../kernels/dispatch.hpp"
#include <cstdint>
#include <iostream>
#include <random>

using namespace af;
const Program normal{{0,1,1},{1,0},{1,0}};
const Program inverted{{0,0,1},{1,0},{0,1}};
std::uint64_t total=0,trees=0;

int brute(const Ints &p,const Ints &cuts,int at=0,int used=0) {
    if(at==int(p.size())) return 0;
    int best=brute(p,cuts,at+1,used);
    if(p[at]>=0 && std::find(cuts.begin(),cuts.end(),at)==cuts.end()) {
        int m=(1<<at)|(1<<p[at]);
        if(!(m&used)) best=std::max(best,1+brute(p,cuts,at+1,used|m));
    }
    return best;
}

void check(const Ints &p) {
    ++trees;
    Index a(p,normal),b(p,inverted);
    Dispatcher adaptive(p,normal);
    Propagation<true> unary(p);
    Propagation<false> early(p);
    Ints edges;
    for(int j=0;j<int(p.size());++j) if(p[j]>=0) edges.push_back(j);
    for(int mask=0;mask<(1<<edges.size());++mask) {
        Ints blocked;
        for(int k=int(edges.size())-1;k>=0;--k) if(mask&(1<<k)) blocked.push_back(edges[k]);
        int answer=brute(p,blocked);
        require(a.query(blocked)==answer && b.query(blocked)==answer,"exhaustive deletion");
        require(adaptive.query(blocked).savings==answer && unary.query(blocked).savings==answer
                && early.query(blocked).savings==answer,"propagation controls");
        if(!blocked.empty()) {
            int first=blocked[0];
            blocked.push_back(first);
            require(b.query(blocked)==answer && unary.query(blocked).savings==answer
                    && adaptive.query(blocked).savings==answer,"duplicate deletion");
        }
        ++total;
    }
}

void enumerate(Ints &p,int n) {
    if(int(p.size())==n) {check(p);return;}
    for(int j=-1;j<int(p.size());++j) {
        p.push_back(j);
        enumerate(p,n);
        p.pop_back();
    }
}

int main(){
    Ints shape;
    for(int n=1;n<=7;++n) enumerate(shape,n);
    std::cout<<trees<<" topologically ordered forests and "<<total<<" restriction sets checked\n";
    std::mt19937 rnd(23121);
    int lcas=0;
    for(int n:{1,2,3,5,7,8,15,16,31,32,127,128,1021,2048,65536,100003}) {
        Ints p(n,-1);
        for(int u=1;u<n;++u) p[u]=rnd()%u;
        Ancestors a(p);
        for(int i=0;i<4000;++i) {
            int x=int(rnd()%n),y=int(rnd()%n);
            int id=a.join(x,y);
            while(x!=y) {
                if(x>y) x=p[x]; else y=p[y];
            }
            require(id==x,"Euler range minimum");
            ++lcas;
        }
    }
    std::cout<<lcas<<" lowest common ancestors verified\n";
    Ints p(200001);
    for(int i=0;i<int(p.size());++i) p[i]=i-1;
    Index deep(p,normal);
    require(deep.base()==100000 && deep.query({1,200000})==99999,"long chain");
    for(int j=0;j<5000;++j) {
        Ints cuts;
        int count=2+int(rnd()%50);
        while(count--) cuts.push_back(1+int(rnd()%200000));
        std::sort(cuts.begin(),cuts.end());
        int prev=0,score=0;
        for(int k:cuts) {score+=(k-prev)/2;prev=k;}
        score+=(int(p.size())-prev)/2;
        require(deep.query(cuts)==score,"chain lengths");
    }
    // Stress restart cleanup and mixed sensitivity with branch and chain cuts.
    int restarted=0,fast=0;
    for(int t=0;t<4;++t) {
        Ints q(1500,-1);
        for(int j=1;j<500;++j) q[j]=(t==3 && rnd()%7==0)?int(rnd()%j):j-1;
        for(int j=0;j<500;++j) {
            q[500+j]=j;
            q[1000+j]=t==0 || (t==1 && rnd()%8==0)?j:500+j;
        }
        Dispatcher adaptive(q,inverted);
        Propagation<true> unary(q);
        Propagation<false> early(q);
        for(int j=0;j<5000;++j) {
            Ints cuts;
            for(int i=int(rnd()%23);i>=0;--i) cuts.push_back(1+int(rnd()%1499));
            Ints seen(q.size());
            for(int x:cuts) seen[x]=1;
            int charge=0;
            Ints busy(q.size());
            for(int i=1499;i>0;--i) if(!seen[i] && !busy[i] && !busy[q[i]]) {
                busy[q[i]]=1;
                ++charge;
            }
            auto result=adaptive.query(cuts);
            restarted+=result.route==Route::Restart;
            fast+=result.route==Route::Propagate;
            require(result.visits<=4*cuts.size() && result.savings==charge &&
                    unary.query(cuts).savings==charge && early.query(cuts).savings==charge,"mixed batch");
        }
    }
    require(restarted && fast,"missing route");
    std::cout<<restarted<<" restart and "<<fast<<" early returns verified among 20000 mixed queries\n";
    auto rejects=[](auto op) {
        bool ok=false;
        try{op();}catch(const std::invalid_argument&){ok=true;}
        require(ok,"missing input check");
    };
    rejects([&](){deep.query({0});});
    rejects([&](){deep.query({2,200001});});
    rejects([](){Index x({-1,2,1},normal);});
    rejects([](){Index x({-1,0},Program{{0,1,0},{1,0},{1,0}});});
    std::cout<<"5000 sets on a 200001-node path and malformed inputs verified\n";
}
