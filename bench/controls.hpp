#pragma once
// Compare independent query algorithms. Every change set starts at the same tree.
#include "../kernels/dispatch.hpp"
#include <memory>
#include <chrono>
#include <ctime>
#include <iostream>
#include <numeric>
#include <queue>
#include <random>
#include <string>

namespace {
using namespace af;
using Wall=std::chrono::steady_clock;
using I64=std::int64_t;
using std::string;

I64 clock_ns() {
    timespec t{};
    if(clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)!=0) throw std::runtime_error("process clock");
    return I64(t.tv_sec)*1000000000LL+t.tv_nsec;
}
I64 difference(Wall::time_point start) {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(Wall::now()-start).count();
}

// Independent, order-free checker. Strip a leaf and its neighbor, deleting
// incident edges. Rebuild the degree sums after each set of restrictions.
class Leaf {
    vector<Ints> neighbors;
    Ints deg,sum,d0,s0,queue;
    const Ints &p;
public:
    explicit Leaf(const Ints &tree):neighbors(tree.size()),d0(tree.size()),s0(tree.size()),p(tree) {
        for(int u=0;u<int(p.size());++u) if(p[u]>=0) {
            int v=p[u];
            neighbors[u].push_back(v);neighbors[v].push_back(u);
            ++d0[u];++d0[v];s0[u]^=v;s0[v]^=u;
        }
    }
    int query(const Ints &cuts) {
        deg=d0;sum=s0;queue.clear();
        for(int u:cuts) {int v=p[u];--deg[u];--deg[v];sum[u]^=v;sum[v]^=u;}
        for(int u=0;u<int(p.size());++u) if(deg[u]==1) queue.push_back(u);
        int taken=0;
        while(!queue.empty()) {
            int u=queue.back();
            queue.pop_back();
            if(deg[u]!=1) continue;
            int v=sum[u];
            require(deg[v]>0,"leaf points to deleted vertex");
            ++taken;
            deg[u]=deg[v]=0;
            for(int other:neighbors[v]) if(deg[other]) {
                int child=p[v]==other?v:other;
                // In the dense timing workload mark cuts using an array.
                if(off[child]) continue;
                sum[other]^=v;
                if(--deg[other]==1) queue.push_back(other);
            }
        }
        return taken;
    }
    vector<Byte> off;
    int solve(const Ints &cuts) {
        off.assign(p.size(),0);
        for(int u:cuts){require(u>0 && u<int(p.size()) && !off[u],"cut list");off[u]=1;}
        return query(cuts);
    }
};

// Classical comparator. Greedily match each unmatched vertex to its parent
// after all descendants have been processed. No learned code is needed.
class Scan {
    Ints p;
    vector<Byte> used,blocked;
public:
    explicit Scan(const Ints &tree):p(tree),used(p.size()),blocked(p.size()) {}
    int query(const Ints &cuts) {
        for(int u:cuts) blocked[u]=1;
        std::fill(used.begin(),used.end(),0);
        int k=0;
        for(int u=int(p.size())-1;u>0;--u)
            if(!blocked[u] && !used[u] && !used[p[u]]) {
                used[p[u]]=1;
                ++k;
            }
        for(int u:cuts) blocked[u]=0;
        return k;
    }
    std::size_t payload() const {return p.size()*sizeof(int)+used.size()+blocked.size();}
};

// A strong practical baseline. Dirty parents are revisited at most once.
// IDs give a reverse topological order. Stop when the state is unchanged.
class Incremental {
    Ints p,num,delta,heap,touched;
    vector<Byte> queued,blocked;
    int base=0;
    void add(int u,int diff) {
        if(!diff) return;
        delta[u]+=diff;
        if(!queued[u]) {
            queued[u]=1;
            heap.push_back(u);
            std::push_heap(heap.begin(),heap.end());
            touched.push_back(u);
        }
    }
public:
    explicit Incremental(const Ints &tree):p(tree),num(p.size()),delta(p.size()),queued(p.size()),blocked(p.size()) {
        for(int u=int(p.size())-1;u>=0;--u) {
            if(num[u]) ++base;
            else if(p[u]>=0) ++num[p[u]];
        }
    }
    int query(const Ints &cuts) {
        int total=base;
        for(int v:cuts) {
            blocked[v]=1;
            if(!num[v]) add(p[v],-1);
        }
        while(!heap.empty()) {
            std::pop_heap(heap.begin(),heap.end());
            int u=heap.back();
            heap.pop_back();
            int diff=int(num[u]+delta[u]==0)-int(num[u]==0);
            total-=diff;
            if(u && !blocked[u]) add(p[u],diff);
        }
        for(int u:touched){queued[u]=0;delta[u]=0;}
        touched.clear();
        for(int u:cuts) blocked[u]=0;
        return total;
    }
    std::size_t payload() const {return 3*p.size()*sizeof(int)+queued.size()+blocked.size();}
};

struct Timing {
    I64 cpu,wall;
};
struct Stopwatch {
    Wall::time_point wall=Wall::now();
    I64 cpu=clock_ns();
    Timing stop() const {return {clock_ns()-cpu,difference(wall)};}
};

} // internal controls
