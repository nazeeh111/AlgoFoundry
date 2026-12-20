// Repeated independent batches. One mutable Dispatcher per worker.
// Public inputs use the same topological parent numbering as edits.hpp.
#pragma once
#include "edits.hpp"
#include <limits>
#include <utility>

namespace af {
enum class Route {Empty,Single,Scan,Propagate,Restart};
struct Answer {
    int savings;
    Route route;
    std::size_t visits;
};

// If Jump is set, skip every maximal run of single-child parents.
// This control does not know which multi-child branches are insensitive.
template<bool Jump>
class Propagation {
    Ints p,num,delta,heap,touched,root,depth;
    vector<Byte> queued,off;
    vector<std::pair<int,int>> cuts;
    int base=0;

    void add(int u,int d) {
        if(!d || u<0) return;
        delta[u]+=d;
        if(queued[u]) return;
        queued[u]=1;
        touched.push_back(u);
        heap.push_back(u);
        std::push_heap(heap.begin(),heap.end());
    }

    void clear(const Ints &blocked) {
        for(int v:blocked) off[v]=0;
        for(int v:touched) {delta[v]=0;queued[v]=0;}
        heap.clear();touched.clear();cuts.clear();
    }

public:
    explicit Propagation(const Ints &tree):
        p(tree),num(p.size()),delta(p.size()),queued(p.size()),off(p.size()) {
        validate(p);
        for(int u=int(p.size())-1;u>=0;--u) {
            if(num[u]) ++base;
            else if(p[u]>=0) ++num[p[u]];
        }
        if constexpr(Jump) {
            root.resize(p.size());depth.resize(p.size());
            Ints degree(p.size());
            for(int v:p) if(v>=0) ++degree[v];
            for(int u=0;u<int(p.size());++u) {
                int v=p[u];
                root[u]=v>=0 && degree[v]==1?root[v]:u;
                depth[u]=v<0?0:1+depth[v];
            }
        }
    }
    Answer query(const Ints &blocked,std::size_t cap=std::numeric_limits<std::size_t>::max()) {
        for(int v:blocked)
            require(v>=0 && v<int(p.size()) && p[v]>=0,"invalid restriction");
        int total=base;
        for(int v:blocked) if(!off[v]) {
            off[v]=1;
            if constexpr(Jump) cuts.emplace_back(root[v],v);
            if(!num[v]) add(p[v],-1);
        }
        if constexpr(Jump) std::sort(cuts.begin(),cuts.end());
        std::size_t visits=0;
        while(!heap.empty() && visits<cap) {
            ++visits;
            std::pop_heap(heap.begin(),heap.end());
            int v=heap.back();
            heap.pop_back();
            int diff=int(num[v]+delta[v]==0)-int(num[v]==0);
            if(!diff) continue;
            int top=v;
            if constexpr(Jump) {
                // A changed value cannot jump through another pending update
                // on this chain. Any such update follows a cut. Stop below it.
                top=root[v];
                if(top!=v) {
                    auto it=std::upper_bound(cuts.begin(),cuts.end(),std::make_pair(top,v));
                    if(it!=cuts.begin() && (it-1)->first==top) top=(it-1)->second;
                }
                if((depth[v]-depth[top])&1) diff=-diff;
                else total-=diff;
            } else total-=diff;
            if(!off[top]) add(p[top],diff);
        }
        bool complete=heap.empty();
        clear(blocked);
        return {complete?total:-1,complete?Route::Propagate:Route::Restart,visits};
    }
    std::size_t payload() const {
        return (3*p.size()+root.size()+depth.size())*sizeof(int)+queued.size()+off.size();
    }
};

// The sparse index is read-only. Propagation state is reset on every exit.
// On a dense request a plain scan uses no tree decomposition at all.
class Dispatcher {
    Ints p;
    Index index;
    Propagation<false> early;
    vector<Byte> used,off;
public:
    Dispatcher(const Ints &tree,const Program &model):
        p(tree),index(p,model),early(p),used(p.size()),off(p.size()) {}

    Answer query(const Ints &cuts) {
        std::size_t k=cuts.size();
        if(!k) return {index.base(),Route::Empty,0};
        if(k==1) return {index.single(cuts[0]),Route::Single,0};
        int bits=0;
        for(std::size_t x=k;x;x>>=1) ++bits;
        if(k>=(p.size()+8*bits-1)/(8*bits)) {
            for(int v:cuts) require(v>=0 && v<int(p.size()) && p[v]>=0,"invalid restriction");
            for(int v:cuts) off[v]=1;
            std::fill(used.begin(),used.end(),0);
            int total=0;
            for(int v=int(p.size())-1;v>=0;--v) {
                int u=p[v];
                if(u>=0 && !off[v] && !used[v] && !used[u]) {
                    used[u]=1;
                    ++total;
                }
            }
            for(int v:cuts) off[v]=0;
            return {total,Route::Scan,0};
        }
        Answer out=early.query(cuts,4*k);
        if(out.route==Route::Restart) out.savings=index.query(cuts);
        return out;
    }
    std::size_t payload() const {
        return p.size()*sizeof(int)+used.size()+off.size()+index.payload()+early.payload();
    }
};
} // namespace af
