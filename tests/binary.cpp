// Exercise the independent, program-generic compiler including rejected models.
#include "../kernels/binary.hpp"
#include <iostream>
#include <numeric>
#include <random>
#include <string>

namespace {
using namespace af;
using std::string;
struct Nonlinear {
    int id;
    int state(int v,int n,int r) const {
        std::uint64_t seed=std::uint64_t(39*id+v+11);
        return ((seed+17*n+101*r+49*r*r+seed*r*n)%73)<35;
    }
    int value(int v,int b) const {
        return (73*v+27*b+5*v*b+id)%43-21;
    }
};

template<class P>
Sum plain(const Ints &p,const P &fn,const Ints &cuts) {
    Ints blocked(p.size()),arity(p.size()),ones(p.size());
    for(int u:cuts) blocked[u]=1;
    Sum out=0;
    for(int i=int(p.size())-1;i>=0;--i) {
        int b=fn.state(i,arity[i],ones[i]);
        out+=fn.value(i,b);
        if(p[i]>=0 && !blocked[i]) {++arity[p[i]];ones[p[i]]+=b;}
    }
    return out;
}
void custom() {
    // Two changes meet exactly at the first stopping ancestor. Evaluate
    // them together before deciding whether the path effect has stopped.
    {
        const Ints parent{-1,0,0,1,3};
        const Machine rule(Program{{0,1,1},{1,0},{1,0}});
        const BinaryIndex<Machine> index(parent,rule);
        require(index.base()==2 && index.query({4})==2 && index.query({2})==2,
                "single deletions at stopping ancestor");
        require(index.query({2,4})==1 && index.ordered({4,2})==1 &&
                plain(parent,rule,{2,4})==1,"joint deletion at stopping ancestor");
    }
    std::mt19937 random(20261220);
    int queries=0,ancestry=0;
    for(int n:{1,2,3,5,7,17,31,64,71,255,1024,4097}) {
        for(int run=0;run<10;++run) {
            Ints p(n,-1);
            for(int i=1;i<n;++i) {
                if(run<4) p[i]=i-1;
                else if(run<6) p[i]=0;
                else if(run<8) p[i]=int(random()%i);
                else if(random()%11) p[i]=int(random()%i);
            }
            Nonlinear rule{run};
            BinaryIndex<Nonlinear> index(p,rule);
            Ancestors a(p);
            for(int i=0;i<200;++i) {
                int x=int(random()%n);
                int j=int(random()%100);
                while(p[x]>=0 && j-->0) x=p[x];
                if(p[x]<0) continue;
                int z=x;
                int t=int(random()%1000);
                while(p[z]>=0 && t-->0) z=p[z];
                int k=z;
                if(k==x) continue;
                int ref=x;
                while(p[ref]!=k) ref=p[ref];
                require(a.towards(k,x)==ref,"child on a path");
                ++ancestry;
            }
            for(int t=0;t<80;++t) {
                Ints cuts;
                int k=t==0?0:t==1?n:int(random()%35);
                for(int j=0;j<k;++j) {
                    int v=t==1?j:int(random()%n);
                    if(p[v]>=0) cuts.push_back(v);
                }
                Sum correct=plain(p,rule,cuts);
                require(index.query(cuts)==correct,"mixed state function");
                index.order(cuts);
                require(index.ordered(cuts)==correct,"sorted mixed state function");
                ++queries;
            }
        }
    }
    auto reject=[](auto f) {
        bool yes=false;
        try {f();} catch(const std::invalid_argument &) {yes=true;}
        require(yes,"missing rejection");
    };
    BinaryIndex<Nonlinear> index({-1,0,0,1,1},Nonlinear{3});
    reject([&](){index.ordered({2,3});});
    reject([&](){index.query({0});});
    reject([&](){index.ordered({3,5});});
    struct Bad {int state(int,int,int) const{return 2;} int value(int,int) const{return 0;}};
    reject([](){BinaryIndex<Bad> bad({-1,0},Bad{});});
    std::cout<<queries<<" general local rules and restriction sets, "<<ancestry<<" tour successors verified\n";
}

const std::array<int,3> tables[6]={{{0,0,0}},{{0,0,1}},{{0,1,0}},{{0,1,1}},{{1,0,1}},{{1,1,1}}};
void check_predictions() {
    int graphs=0,requests=0;
    std::int64_t evals=0,disagreements=0,sorts=0;
    Ints failed(96);
    string tag;
    int n,q;
    while(std::cin>>tag>>n>>q) {
        require(n>0&&n<=4096&&q>=1&&q<=7,"dimensions");
        Ints p(n);
        for(int &v:p) require(bool(std::cin>>v),"parent id");
        vector<Ints> keys(q),expected(q,Ints(96));
        Ints actual(q);
        for(int t=0;t<q;++t) {
            int k;
            require(bool(std::cin>>k)&&k>=0&&k<n,"edits");
            keys[t].resize(k);
            for(int &v:keys[t]) require(bool(std::cin>>v),"child id");
            require(bool(std::cin>>actual[t]),"value");
            for(int &v:expected[t]) require(bool(std::cin>>v),"prediction");
        }
        for(int i=0;i<96;++i) {
            int f=i/16,u=(i/4)%4;
            Program param{tables[f],{u/2,u%2},{(i/2)%2,i%2}};
            Machine machine(param);
            BinaryIndex<Machine> engine(p,machine);
            ++evals;
            for(int t=0;t<q;++t) {
                Ints data=keys[t];
                auto ans=engine.query(data);
                engine.order(data);
                auto second=engine.ordered(data);
                require(ans==expected[t][i] && second==ans,"altered model answer");
                if(ans!=actual[t]) {++failed[i];++disagreements;}
                ++sorts;
            }
        }
        ++graphs;requests+=q;
    }
    require(std::cin.eof() && graphs==432 && requests==2970,"panel incomplete");
    std::cout<<graphs<<" "<<requests<<" "<<evals<<" "<<sorts<<" "<<disagreements<<"\n";
    for(int i=0;i<96;++i) std::cout<<(i?" ":"")<<failed[i];
    std::cout<<"\n";
}
}
int main(int argc,char **argv) {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    if(argc==2 && std::string(argv[1])=="predictions") check_predictions();
    else {require(argc==1,"bad option");custom();}
}
