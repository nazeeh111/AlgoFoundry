#pragma once
// Exact origin-aligned rectangular blocking of finite, separable lower sets.
// All decisions use integer arithmetic. No reference prices are inputs.
#include <algorithm>
#include <array>
#include <cstdint>
#include <numeric>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>

namespace radix {
using Size=std::uint64_t;
constexpr int max_radius=300, max_axes=9;
using Counts=std::array<Size,max_radius+2>;
using Prices=std::array<Size,2*max_radius+3>;
using Shape=std::array<int,max_axes>;

inline void insist(bool ok,const char* why){
    if(!ok)throw std::invalid_argument(why);
}

enum class Region { linear, quadratic, triangular, product };
inline Region family(const std::string& name) {
    if(name=="line")return Region::linear;
    if(name=="ball")return Region::quadratic;
    if(name=="rotor")return Region::triangular;
    if(name=="cross")return Region::product;
    throw std::invalid_argument("unknown region");
}

struct Answer {
    Shape shape{};
    Size volume=0,entries=0,slots=0;
    Size prefixes=0,sections=0,candidates=0,lower_cuts=0,plateaus=0,leaves=0;
};

struct Options {
    bool dyadic=false;        // restrict the admissible alphabet
    bool ascending=false;     // reverse the axis heuristic
    bool independent=false;   // price each sibling separately
    bool trim=true;           // remove dominated widths and use the face bound
};

// Multiplicative residuals are rounded down at every division. The
// integer identity floor(floor(v/a)/b) = floor(v/(ab)) makes this exact.
class Search {
    int n,dim,minimum;
    Size capacity;
    Region kind;
    Options config;
    Shape w{},order{},side{},extent{};
    std::array<Counts,max_axes+1> suffix{};
    Answer best;

    int residual(int i,int v,int x) const {
        switch(kind) {
        case Region::linear: return v-w[i]*x;
        case Region::quadratic: return v-w[i]*x*x;
        case Region::triangular: return v-w[i]*x*(x+1)/2;
        case Region::product: return v/(1+w[i]*x);
        }
        throw std::logic_error("invalid family");
    }

    void initialize() {
        for(int j=0;j<dim;++j){
            side[j]=1;
            order[j]=j;
            // First excluded coordinate, also the largest useful side.
            while(residual(j,n,extent[j])>=minimum)++extent[j];
        }
        std::stable_sort(order.begin(),order.begin()+dim,[&](int a,int b){
            return config.ascending?w[a]<w[b]:w[a]>w[b];
        });
        for(int t=minimum;t<=n;++t)suffix[dim][t]=1;
        for(int k=dim-1;k>=0;--k){
            const int i=order[k];
            for(int t=minimum;t<=n;++t)
                for(int j=0;;++j){
                    const int u=residual(i,t,j);
                    if(u<minimum)break;
                    suffix[k][t]+=suffix[k+1][u];
                }
        }
        const Size volume=suffix[0][n];
        insist(volume && volume<=capacity,"initial set does not fit");
        best.entries=best.slots=best.volume=volume;
        best.shape=side;
    }

    // Conditional counts at each single coordinate of the next axis.
    // All untouched later axes use unit spacing. Different choices of
    // side on this axis then require additions on the same short array.
    void price(const Counts& prefix,int k,int lo,int& hi,Size scale,Prices& costs) {
        const int i=order[k];
        const int end=extent[i];
        Counts face{};
        for(int t=minimum;t<=n;++t)if(prefix[t]){
            const auto a=prefix[t];
            for(int j=0;j<(config.independent?1:end);++j){
                int u=residual(i,t,j);
                if(u<minimum)break;
                face[j]+=a*suffix[k+1][u];
                ++best.sections;
            }
        }
        // Every sibling contains the entire slice at coordinate zero.
        // Terminate by this lower bound, never by a rejected non-unit width.
        int limit=end;
        if(config.dyadic) {
            // The first side that covers the entire axis need not be
            // a power of two. Include the next power in that language.
            limit=1;
            while(limit<end)limit*=2;
        }
        hi=int(std::min<Size>(limit,capacity/scale/face[0]));
        for(int r=lo;r<=hi;++r){
            if(config.dyadic && (r&(r-1)))continue;
            Size v=face[0];
            if(config.independent){
                for(int t=minimum;t<=n;++t)if(prefix[t]){
                    for(int j=r;j<end;j+=r){
                        const int u=residual(i,t,j);
                        if(u<minimum)break;
                        v+=prefix[t]*suffix[k+1][u];
                        ++best.sections;
                    }
                }
            } else {
                for(int j=r;j<end;j+=r)v+=face[j];
            }
            ++best.candidates;
            costs[r]=v;
        }
    }

    void descend(int k,Size scale,const Counts& prefix) {
        ++best.prefixes;
        const int i=order[k];
        // Each occupied prefix survives at suffix zero in every completion.
        if(config.trim && std::accumulate(prefix.begin(),prefix.begin()+n+1,Size(0))>best.entries){
            ++best.lower_cuts;
            return;
        }
        const int lo=(k && w[i]==w[order[k-1]])?side[order[k-1]]:1;
        Prices fees{};
        int hi;
        price(prefix,k,lo,hi,scale,fees);
        for(int r=hi;r>=lo;--r){
            const Size h=fees[r];
            if(!h)continue;
            if(config.trim && r>lo && h==fees[config.dyadic?r/2:r-1]){
                ++best.plateaus;
                continue;
            }
            if(h>capacity/scale/r)continue;
            const Size use=scale*r;
            side[i]=r;
            if(k+1==dim){
                ++best.leaves;
                Size slots=use*h;
                if(std::tie(h,slots,side)<std::tie(best.entries,best.slots,best.shape)){
                    best.entries=h;
                    best.slots=slots;
                    best.shape=side;
                }
            } else {
                Counts next{};
                for(int t=minimum;t<=n;++t)if(prefix[t]){
                    for(int j=0;j<extent[i];j+=r){
                        const int u=residual(i,t,j);
                        if(u<minimum)break;
                        next[u]+=prefix[t];
                    }
                }
                descend(k+1,use,next);
            }
            side[i]=1;
        }
    }

public:
    Search(Region region,int radius,const std::vector<int>& weights,Size slots,Options policy={}):
        n(radius),dim(int(weights.size())),minimum(region==Region::product),
        capacity(slots),kind(region),config(policy){
        insist(n>=2 && n<=max_radius && dim>=1 && weights.size()<=max_axes,"shape outside bounds");
        for(int i=0;i<dim;i++){
            insist(weights[i]>=1 && weights[i]<=n,"invalid axis cost");
            w[i]=weights[i];
        }
        initialize();
    }
    Answer solve() {
        insist(!best.prefixes,"a search object can run only once");
        Counts start{};
        start[n]=1;
        descend(0,1,start);
        return best;
    }
};
} // namespace radix
