// Compute the exact out-of-sample range at fixed source score and
// minimum number of intervals. No model is chosen for deployment here.
//
// The suffix state is the mask acquired after the first purchase.
// An interval receives prefix-count differences rather than a fresh
// pass over its examples. A second DAG chooses the threshold gaps.
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using std::cin;
using std::cout;
using std::vector;
constexpr int inf=100000000;
void check(bool t,const char* reason) {
    if(!t) throw std::runtime_error(reason);
}
template<class T=int> T input(){
    T t{};
    check(static_cast<bool>(cin>>t),"missing value");
    return t;
}
struct Value {
    int source,lo,hi;
};
struct Block {
    int left,right;
    vector<int> order;
};

class Solver {
    int d,first,n,size;
    vector<long long> keys;
    vector<int> lower,mass;
    vector<int> ids;
    struct Pair {std::uint16_t t=0,q=0;};
    vector<Pair> counts;
    vector<Value> dp;
    vector<unsigned char> pending;

    int compress(int m) const {
        return (m&((1<<first)-1))|((m>>(first+1))<<first);
    }
    void record(int start,bool target){
        int k=input();
        check(k>=0&&k<=(1<<d),"invalid number of proofs");
        std::fill(pending.begin(),pending.end(),1);
        for(int j=0;j<k;++j){
            const int m=input();
            check(m>0 && m<(1<<d) && std::popcount(unsigned(m))>=2,"invalid proof");
            pending[compress(m)]=0;
        }
        for(int b=1;b<size;b*=2)
            for(int m=0;m<size;m+=2*b)
                for(int j=0;j<b;++j)
                    pending[m+b+j]&=pending[m+j];
        auto* p=counts.data()+start*size;
        for(int m=0;m<size;++m){
            if(target) p[m].q+=pending[m];
            else p[m].t+=pending[m];
        }
    }
    struct Delta {int t,q;};
    Delta live(int l,int r,int mask) const {
        const auto& a=counts[l*size+mask];
        const auto& b=counts[r*size+mask];
        return {b.t-a.t,b.q-a.q};
    }
    // Retain both extremes at the best training value. No target cost
    // can affect whether an arc is admissible.
    Value interval(int l,int r){
        dp[size-1]={0,0,0};
        for(int m=size-2;m>=0;--m){
            auto a=live(l,r,m);
            if(!a.t&&!a.q){dp[m]={0,0,0};continue;}
            int rest=(size-1)^m;
            Value best=dp[m|(rest&-rest)];
            while((rest&=rest-1)){
                const Value z=dp[m|(rest&-rest)];
                if(z.source<best.source)best=z;
                else if(z.source==best.source){
                    best.lo=std::min(best.lo,z.lo);
                    best.hi=std::max(best.hi,z.hi);
                }
            }
            dp[m]={a.t+best.source,a.q+best.lo,a.q+best.hi};
        }
        auto a=live(l,r,0);
        auto b=dp[0];
        return {a.t+b.source,a.q+b.lo,a.q+b.hi};
    }
    bool feasible(int l,int r){
        const auto v=interval(l,r);
        check(v.source>=lower[r]-lower[l],"invalid supplied lower bound");
        return v.source==lower[r]-lower[l];
    }
    vector<int> reconstruct(int l,int r,bool high){
        check(feasible(l,r),"nonoptimal selected edge");
        vector<int> seq{first};
        int m=0;
        while(m<size-1){
            auto a=live(l,r,m);
            auto val=dp[m];
            const int prev=m;
            for(int j=0;j<d-1;++j) if(!(m&(1<<j))){
                auto w=dp[m|(1<<j)];
                if(a.t+w.source==val.source &&
                    a.q+(high?w.hi:w.lo)==(high?val.hi:val.lo)){
                    seq.push_back(ids[j]);m|=1<<j;break;
                }
            }
            check(m!=prev,"invalid subpath");
        }
        return seq;
    }
    // Longest feasible prefixes or suffixes certify the earliest and
    // latest possible boundaries in a minimum-cardinality segmentation.
    vector<int> greedy(bool reverse){
        auto at=[&](int u){return reverse?n-u:u;};
        vector<int> ans{at(0)};
        int p=0;
        while(p<n){
            int l=p,r=n+1;
            while(l+1<r){
                int t=(l+r)/2;
                if(reverse?feasible(n-t,n-p):feasible(p,t))l=t;
                else r=t;
            }
            check(l>p && mass[at(l)]!=mass[at(p)],"infeasible source-only bound");
            p=l;
            ans.push_back(at(p));
        }
        if(reverse)std::reverse(ans.begin(),ans.end());
        return ans;
    }
    void program(const vector<Block>& p,long long value)const{
        cout<<"{\"cost\":"<<value<<",\"program\":{\"first\":"<<first<<",\"cuts\":[";
        for(size_t i=1;i<p.size();++i){
            if(i>1)cout<<',';
            const int k=p[i].left;
            cout<<std::midpoint(keys[k-1],keys[k]);
        }
        cout<<"],\"orders\":[";
        for(size_t i=0;i<p.size();++i){
            if(i)cout<<',';
            cout<<'[';
            for(int j=0;j<d;++j){
                if(j)cout<<',';
                cout<<p[i].order[j];
            }
            cout<<']';
        }
        cout<<"]}}";
    }
public:
    Solver(){
        d=input();first=input();n=input();
        check(d>=2 && d<=12 && first>=0 && first<d && n>0 && n<=24000,"shape");
        size=1<<(d-1);
        for(int i=0;i<d;++i)if(first!=i)ids.push_back(i);
        counts.resize(size*(n+1));
        pending.resize(size);
        dp.resize(size);
        mass.push_back(0);lower.push_back(0);
        int seen=0;
        for(int i=0;i<n;++i){
            const auto v=input<long long>();
            check(i==0||keys.back()<v,"unordered values");keys.push_back(v);
            const int bill=input(),a=input(),b=input();
            check(a>=0&&a<=10000&&b>=0&&b<=60000&&a+b>0&&bill>=2*a&&bill<=d*a,"bad group");
            seen+=a+b;
            check(seen<=60000,"too many rows");
            lower.push_back(lower.back()+bill);mass.push_back(mass.back()+a);
            std::copy_n(counts.begin()+i*size,size,counts.begin()+(i+1)*size);
            for(int j=0;j<a+b;++j)record(i+1,j>=a);
        }
        check(mass.back()>0,"empty source");
    }

    void run(bool shape){
        auto end=greedy(false);
        auto start=greedy(true);
        check(start.size()==end.size(),"inconsistent number of intervals");
        int k=int(end.size())-1;
        long long edges=0,largest=0;
        for(int i=1;i<=k;++i){
            check(start[i]<=end[i],"empty layer");
            long long layer=1LL*(end[i]-start[i]+1)*(end[i-1]-start[i-1]+1);
            edges+=layer;
            largest=std::max(largest,layer);
        }
        cout<<"{\"minimum\":"<<lower.back()<<",\"cuts\":"<<k-1
            <<",\"possible_edges\":"<<edges<<",\"largest_layer\":"<<largest;
        if(shape){cout<<"}\n";return;}

        struct State {int lo=inf,hi=-1,from_lo=-1,from_hi=-1;};
        vector<vector<State>> stage;
        stage.emplace_back(1);
        stage[0][0]={0,0,-1,-1};
        long long accepted=0,considered=0;
        for(int i=1;i<=k;++i){
            stage.emplace_back(end[i]-start[i]+1);
            for(int l=start[i-1];l<=end[i-1];++l){
                const auto& a=stage[i-1][l-start[i-1]];
                if(a.lo==inf) continue;
                for(int r=std::max(l+1,start[i]);r<=end[i];++r){
                    if(mass[l]==mass[r])continue;
                    ++considered;
                    const Value val=interval(l,r);
                    if(val.source!=lower[r]-lower[l])break;
                    ++accepted;
                    auto& b=stage.back()[r-start[i]];
                    if(a.lo+val.lo<b.lo){b.lo=a.lo+val.lo;b.from_lo=l;}
                    if(a.hi+val.hi>b.hi){b.hi=a.hi+val.hi;b.from_hi=l;}
                }
            }
        }
        cout<<",\"accepted\":"<<accepted<<",\"considered\":"<<considered;
        for(bool high:{false,true}){
            vector<Block> blocks;
            int r=n;
            for(int i=k;i>0;--i){
                const auto& z=stage[i][r-start[i]];
                int l=high?z.from_hi:z.from_lo;
                check(l>=0&&l<r,"no complete path");
                blocks.push_back(Block{l,r,reconstruct(l,r,high)});
                r=l;
            }
            std::reverse(blocks.begin(),blocks.end());
            cout<<(high?",\"worst\":" : ",\"best\":");
            program(blocks,high?stage.back()[0].hi:stage.back()[0].lo);
        }
        cout<<"}\n";
    }
};
}
int main(int argc,char** argv){
    try{
        const bool shape=argc==2 && std::string(argv[1])=="--shape";
        check(shape||argc==1,"invalid option");
        Solver solver;
        solver.run(shape);
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
