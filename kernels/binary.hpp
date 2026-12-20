// Evaluation of arbitrary symmetric Boolean tree messages after edge removals.
// No matching test or matching recurrence is used here. See docs/binary.md.
#pragma once
#include "edits.hpp"
#include <utility>

namespace af {
using Sum=std::int64_t;

// A concrete dictionary of all learned and unsuccessful candidate transitions.
// A Rule can instead provide any O(1) state(vertex, arity, number of ones)
// and value(vertex, state) functions with bounded integer outputs.
class Machine {
    Program c;
    int identity;
public:
    explicit Machine(const Program &model):c(model),identity(0) {
        for(int q:c.op) require(q==0||q==1,"invalid binary operation");
        for(int q:c.unary) require(q==0||q==1,"invalid unary operation");
        for(int x:{0,1}) for(int y:{0,1}) for(int z:{0,1})
            require(c.op[c.op[x+y]+z]==c.op[x+c.op[y+z]],"nonassociative");
        if(c.op[1]==0 && c.op[2]==1) identity=1;
    }
    int state(int,int n,int ones) const {
        int bit;
        if(n==0) bit=identity;
        else if(n==1) bit=ones;
        else if(c.op[0]==0 && c.op[2]==1) bit=c.op[1]?(ones>0):(ones==n);
        else if(c.op[0]==c.op[1]) bit=c.op[0];
        else bit=(ones&1)^((n-1)&c.op[0]);
        return c.unary[bit];
    }
    int value(int,int bit) const {return c.cost[bit];}
};

template<class Rule>
class BinaryIndex {
    struct Frame {
        int id;
        bool cut;
        int lost=0;
        int delta=0;
    };
    Rule program;
    Ints parent,arity,ones,stop;
    vector<Byte> bit;
    vector<Sum> prefix;
    Ancestors tour;
    int nil;
    Sum total=0;

    void valid(int v) const {
        require(v>=0 && v<nil && parent[v]!=nil,"invalid disabled child");
    }
    int eval(int v,int n,int r) const {
        require(0<=r && r<=n,"invalid input counts");
        int b=program.state(v,n,r);
        require(b==0 || b==1,"expected a binary state");
        return b;
    }
    Sum fee(int v) const {
        return Sum(program.value(v,1-bit[v]))-program.value(v,bit[v]);
    }
    // Charge v itself, plus the open path from v to the next virtual
    // ancestor. A single changed child either toggles a bit or stops.
    void settle(Frame v,Frame &target,Sum &answer) const {
        int x=v.id, a=target.id;
        int b=eval(x,arity[x]-v.lost,ones[x]+v.delta);
        if(b!=bit[x]) answer+=fee(x);
        if(v.cut) {
            int p=parent[x];
            if(p==a) {
                ++target.lost;
                target.delta-=bit[x];
                return;
            }
            // A deletion changes arity as well as population. No other
            // change can reach this strict interior parent from below.
            if(eval(p,arity[p]-1,ones[p]-bit[x])==bit[p]) return;
            x=p;
            answer+=fee(x);
        } else if(b==bit[x]) return;
        int stalled=stop[x];
        if(tour.depth(stalled)>tour.depth(a)) {
            answer+=prefix[parent[x]]-prefix[stalled];
            return;
        }
        answer+=prefix[parent[x]]-prefix[a];
        // Equality is intentional. A toggle that is harmless individually
        // can matter in the presence of other changes at this very vertex.
        if(a!=nil) target.delta+=1-2*bit[tour.towards(a,x)];
    }
public:
    BinaryIndex(const Ints &tree,Rule rule):
        program(std::move(rule)),parent(tree),arity(tree.size()),ones(tree.size()),
        stop(tree.size()),bit(tree.size()),prefix(tree.size()+1),tour(tree),nil(int(tree.size())) {
        for(int i=nil-1;i>=0;--i) {
            if(parent[i]<0) parent[i]=nil;
            int u=parent[i];
            bit[i]=Byte(eval(i,arity[i],ones[i]));
            total+=program.value(i,bit[i]);
            if(u!=nil) {++arity[u];ones[u]+=bit[i];}
        }
        for(int i=0;i<nil;++i) {
            int u=parent[i];
            prefix[i]=prefix[u]+fee(i);
            stop[i]=(u==nil||eval(u,arity[u],ones[u]+1-2*bit[i])==bit[u])?u:stop[u];
        }
    }
    Sum base() const {return total;}
    std::size_t payload() const {
        return tour.payload()+parent.size()*4*sizeof(int)+bit.size()+prefix.size()*sizeof(Sum);
    }
    void order(Ints &cuts) const {
        for(int v:cuts) valid(v);
        std::sort(cuts.begin(),cuts.end(),[this](int x,int y){return tour.before(x,y);});
    }
    Sum ordered(const Ints &cuts) const {
        if(cuts.empty()) return total;
        vector<Frame> pending;
        pending.reserve(2*cuts.size()+1);
        pending.push_back({nil,false});
        Sum answer=total;
        auto pop=[&](){
            Frame last=pending.back();
            pending.pop_back();
            settle(last,pending.back(),answer);
        };
        int prev=nil;
        for(int v:cuts) {
            valid(v);
            if(v==prev) continue;
            require(tour.before(prev,v),"expected DFS order");
            int fork=tour.join(prev,v);
            while(pending.size()>1 && tour.depth(pending[pending.size()-2].id)>=tour.depth(fork)) pop();
            if(pending.back().id!=fork) {
                Frame last=pending.back();
                pending.back()={fork,false};
                settle(last,pending.back(),answer);
            }
            pending.push_back({v,true});
            prev=v;
        }
        while(pending.size()>1) pop();
        return answer;
    }
    Sum query(Ints cuts) const {
        order(cuts);
        return ordered(cuts);
    }
};
} // namespace af
