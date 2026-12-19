// Bidirectional factorization of a sparse matrix of Laurent polynomials.
// No subtraction, multiplication of data, or boundary assumptions are needed.
#pragma once
#include "state.hpp"
#include <fstream>
#include <random>
namespace af {
struct Problem {
    string name;
    int inputs=0, outputs=0;
    Terms edges;
    vector<Op> lhs, rhs;  // input definitions and pending output contributions
    int nrow() const { return outputs + int(rhs.size()); }
    int ncol() const { return inputs + int(lhs.size()); }
    int cost() const { return int(lhs.size()+rhs.size()+edges.size())-outputs; }
};
bool read_matrix(istream& is,Problem& p) {
    p=Problem{};
    if(!(is>>p.name)) return false;
    if(p.name.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.")!=string::npos)
        throw runtime_error("bad name");
    int n;
    if(!(is>>p.inputs>>p.outputs>>n)||n<1||n>2048||p.inputs<1||p.outputs<1||
       p.inputs>n||p.outputs>n) throw runtime_error("bad shape");
    vector<int> rows(p.outputs),cols(p.inputs);
    for(int i=0;i<n;i++){
        Term t;
        if(!(is>>t.row>>t.id>>t.p.x>>t.p.y>>t.p.z)||
           t.row<0||t.row>=p.outputs||t.id<0||t.id>=p.inputs) throw runtime_error("bad edge");
        for(int x:{t.p.x,t.p.y,t.p.z}) if(x < -100000||x>100000) throw runtime_error("bad shift");
        ++rows[t.row]; ++cols[t.id]; p.edges.push_back(t);
    }
    if(count(rows.begin(),rows.end(),0)||count(cols.begin(),cols.end(),0))
        throw runtime_error("unused input or empty output");
    sort(p.edges.begin(),p.edges.end());
    for(int i=1;i<n;i++) if(!(p.edges[i-1]<p.edges[i])) throw runtime_error("duplicate edge");
    return true;
}
Point translate(Point p,Point q) {return {p.x+q.x,p.y+q.y,p.z+q.z};}
struct Move {
    Op pair;
    bool reverse;
    vector<Edge> matching;
    int raw, contexts;
    vector<Edge> all;
    int size() const {return int(matching.size());}
    int gain() const {return size()-1;}
};
struct Disjoint {
    vector<int> parent;
    explicit Disjoint(int n):parent(n,-1){}
    int root(int x) {return parent[x]<0?x:parent[x]=root(parent[x]);}
    void join(int x,int y){
        x=root(x); y=root(y);
        if(x==y) return;
        if(parent[x]>parent[y]) swap(x,y);
        parent[x]+=parent[y]; parent[y]=x;
    }
};
enum Direction { BOTH, FORWARD, BACKWARD };
struct Frontier {
    Direction direction=BOTH;
    vector<Move> moves;
    vector<int> degree, strongest;
    int active=0, parts=0, cap=0, largest=0;
    int64_t witnesses=0; // pair descriptions with multiplicity, not distinct four-sets
    explicit Frontier(int n):degree(n),strongest(n){}
};
int ceil_log(int n) {
    int i=0;
    while((1<<i)<n) ++i;
    return i;
}
bool disjoint(Edge e,Edge f) {
    return e.first!=f.first&&e.first!=f.second&&e.second!=f.first&&e.second!=f.second;
}
bool prefer(const Move& a,const Move& b) {
    if(a.size()!=b.size()) return a.size()>b.size();
    if(a.raw!=b.raw) return a.raw>b.raw;
    if(a.pair.d.dist()!=b.pair.d.dist()) return a.pair.d.dist()<b.pair.d.dist();
    if(a.reverse!=b.reverse) return !a.reverse;
    return a.pair<b.pair;
}
struct Filter {
    Frontier& dst;
    Disjoint& ds;
    const Problem& s;
    vector<int> seen, ends;
    int stamp=0;
    Filter(Frontier& f,Disjoint& d,const Problem& p)
        :dst(f),ds(d),s(p),seen(p.edges.size(),-1),ends(p.edges.size(),-1){}
    void add(Op op,bool rev,vector<Edge> raw) {
        if(raw.size()<2) return;
        auto context=[&](int i){return rev?s.edges[i].id:s.edges[i].row;};
        ++stamp;
        int count=int(raw.size()), prev=-1, overlaps=0;
        Move m{op,rev,{},count,0,{}};
        for(auto e:raw) {
            overlaps+=ends[e.first]==stamp;
            ends[e.second]=stamp;
            if(seen[e.first]==stamp||seen[e.second]==stamp) continue;
            seen[e.first]=seen[e.second]=stamp;
            m.matching.push_back(e);
            if(context(e.first)!=prev) {prev=context(e.first); ++m.contexts;}
        }
        if(m.size()<2) return;
        // Each edge intersects at most two others in this path forest. A
        // three-edge path's middle edge alone lacks a disjoint witness.
        dst.witnesses+=int64_t(count)*(count-1)/2-overlaps;
        for(auto e:raw) {
            if(count==3 && none_of(raw.begin(),raw.end(),[e](Edge f){return disjoint(e,f);})) continue;
            for(int i:{e.first,e.second}){
                ++dst.degree[i];
                dst.strongest[i]=max(dst.strongest[i],m.gain());
                ds.join(i,m.matching[0].first);
            }
        }
        m.all=std::move(raw);
        dst.moves.push_back(std::move(m));
    }
};
// One table per direction. Unordered map traversal never affects the result.
void enumerate(const Problem& s,bool rev,Filter& filter,Meter& meter) {
    const int n=int(s.edges.size());
    vector<int> order(n);
    iota(order.begin(),order.end(),0);
    auto key=[&](int i) {
        Term t=s.edges[i];
        if(rev) swap(t.row,t.id);
        return t;
    };
    if(rev) sort(order.begin(),order.end(),[&](int i,int j){return key(i)<key(j);});
    struct Group {Edge first; int index;};
    unordered_map<Op,Group,Hash> index;
    index.reserve(4*n);
    struct Bucket {Op key; vector<Edge> edges;};
    vector<Bucket> buckets;
    for(int i=0;i<n;i++) {
        Term t=key(order[i]);
        for(int j=i+1;j<n;j++) {
            Term u=key(order[j]);
            if(t.row!=u.row) break;
            ++meter.pairs;
            Op k{t.id,u.id,u.p-t.p};
            Edge e{order[i],order[j]};
            auto it=index.emplace(k,Group{e,-1});
            if(it.second) continue;
            auto& g=it.first->second;
            if(g.index<0) {
                g.index=int(buckets.size());
                buckets.push_back({k,{g.first}});
            }
            buckets[g.index].edges.push_back(e);
        }
    }
    for(auto& bucket:buckets) filter.add(bucket.key,rev,std::move(bucket.edges));
}
void finalize(Frontier& f,const Disjoint& ds,Meter& meter){
    // At a one-by-one root, transposed siblings have identical residual
    // structures up to a row/column exchange. Keep both for controlled tests.
    for(int x:ds.parent) if(x<-1) {
        int e=-x;
        f.active+=e; ++f.parts; f.largest=max(f.largest,e);
        f.cap+=e-1-ceil_log(e);
    }
    sort(f.moves.begin(),f.moves.end(),prefer);
    meter.candidates+=f.moves.size();
}
Frontier inspect(const Problem& s,Meter& meter,Direction side=BOTH) {
    ++meter.states;
    int n=int(s.edges.size());
    Frontier f(n);
    f.direction=side;
    Disjoint ds(n);
    Filter filter(f,ds,s);
    if(side!=BACKWARD) enumerate(s,false,filter,meter);
    if(side!=FORWARD) enumerate(s,true,filter,meter);
    finalize(f,ds,meter);
    return f;
}
Problem contract(const Problem& s,const Move& k,vector<int>* map=nullptr){
    Problem b{s.name,s.inputs,s.outputs,{},s.lhs,s.rhs};
    if(k.reverse) b.rhs.push_back(k.pair);
    else b.lhs.push_back(k.pair);
    vector<char> used(s.edges.size());
    for(auto [i,j]:k.matching){
        auto t=s.edges[i];
        used[i]=used[j]=1;
        if(k.reverse) t.row=s.nrow(); else t.id=s.ncol();
        b.edges.push_back(t);
    }
    for(size_t i=0;i<s.edges.size();i++) if(!used[i]) b.edges.push_back(s.edges[i]);
    sort(b.edges.begin(),b.edges.end());
    if(map) {
        map->assign(s.edges.size(),-1);
        int pos=0;
        for(size_t i=0;i<s.edges.size();i++) if(!used[i]) {
            while(b.edges[pos]<s.edges[i]) ++pos;
            (*map)[i]=pos++;
        }
        for(auto [i,j]:k.matching){
            Term t=s.edges[i];
            if(k.reverse) t.row=s.nrow(); else t.id=s.ncol();
            (*map)[i]=int(lower_bound(b.edges.begin(),b.edges.end(),t)-b.edges.begin());
        }
    }
    return b;
}
State compile(const Problem& s){
    State r{s.name,s.outputs,{},s.lhs};
    vector<Terms> accum(s.nrow());
    for(auto t:s.edges) accum[t.row].push_back(t);
    for(int i=s.nrow()-1;i>=0;--i) {
        Terms layer=std::move(accum[i]);
        if(layer.empty()) throw logic_error("lost output");
        while(layer.size()>1) {
            Terms next;
            for(size_t j=0;j<layer.size();j+=2) {
                auto a=layer[j];
                if(j+1<layer.size()) {
                    const auto& b=layer[j+1];
                    r.ops.push_back({a.id,b.id,b.p-a.p});
                    a.id=s.inputs+int(r.ops.size())-1;
                }
                next.push_back(a);
            }
            layer.swap(next);
        }
        auto v=layer.front();
        if(i<s.outputs) r.terms.push_back(v);
        else {
            const auto& o=s.rhs[i-s.outputs];
            accum[o.a].push_back({o.a,v.id,v.p});
            accum[o.b].push_back({o.b,v.id,translate(v.p,o.d)});
        }
    }
    reverse(r.terms.begin(),r.terms.end());
    if(int(r.ops.size())!=s.cost()) throw logic_error("accounting mismatch");
    return r;
}
} // namespace af

namespace af {
// After a contraction delete right endpoints and recolor left endpoints.
// Undoing this recoloring maps any live child pair group into exactly one
// live parent group. Within a group only four membership patterns can occur.
struct Work {
    Meter meter;
    int64_t visits=0, enrich=0;
    int64_t units() const { return meter.pairs+visits+enrich; }
};
Frontier refine(const Problem& b,const Frontier& parent,const Move& k,
                const vector<int>& map,Work& work){
    ++work.meter.states;
    Frontier f(int(b.edges.size()));
    f.direction=parent.direction;
    Disjoint ds(int(b.edges.size()));
    Filter filter(f,ds,b);
    int fresh=k.reverse?b.nrow()-1:b.ncol()-1;
    auto changed=[&](int i) {
        return (k.reverse?b.edges[i].row:b.edges[i].id)==fresh;
    };
    for(auto& g:parent.moves){
        const bool across=k.reverse!=g.reverse;
        array<vector<Edge>,4> lists;
        work.visits+=g.raw;
        for(auto [u,v]:g.all) {
            int i=map[u],j=map[v];
            if(i<0||j<0) continue;
            int l=changed(i),r=changed(j);
            if(across&&l!=r) continue;
            // New identifiers follow every pre-existing identifier.
            if(!across&&l&&!r) swap(i,j);
            lists[across?0:2*l+r].emplace_back(i,j);
        }
        for(auto& list:lists) if(list.size()>=2) {
            auto key=[&](int i) {
                auto t=b.edges[i];
                if(g.reverse) swap(t.row,t.id);
                return t;
            };
            // A common displacement makes source order a path order.
            sort(list.begin(),list.end(),[&](Edge x,Edge y){return key(x.first)<key(y.first);});
            auto x=key(list[0].first),y=key(list[0].second);
            filter.add({x.id,y.id,y.p-x.p},g.reverse,std::move(list));
        }
    }
    finalize(f,ds,work.meter);
    return f;
}
void equivalent(const Frontier& f,const Frontier& g) {
    if(f.direction!=g.direction||f.moves.size()!=g.moves.size()||f.degree!=g.degree||f.strongest!=g.strongest||
       f.witnesses!=g.witnesses||f.active!=g.active||f.parts!=g.parts||f.cap!=g.cap||
       f.largest!=g.largest) throw logic_error("residual statistics differ");
    for(size_t i=0;i<f.moves.size();++i) {
        auto& a=f.moves[i]; auto& b=g.moves[i];
        if(!(a.pair==b.pair)||a.reverse!=b.reverse||a.all!=b.all||
           a.matching!=b.matching||a.contexts!=b.contexts)
             throw logic_error("inherited action failed differential check");
    }
}
struct Node {Problem s; Frontier f;};
Node child(const Node& node,int i,Work& work,Direction side,bool audit=false,bool rebuild=false) {
    const auto& k=node.f.moves.at(i);
    rebuild=rebuild||node.f.direction!=side;
    vector<int> map;
    Problem b=contract(node.s,k,rebuild?nullptr:&map);
    Frontier f=rebuild?inspect(b,work.meter,side):refine(b,node.f,k,map,work);
    if(audit) {
        Meter check;
        equivalent(f,inspect(b,check,side));
        if(node.s.cost()-k.gain()!=b.cost()) throw logic_error("wrong savings");
    }
    return {std::move(b),std::move(f)};
}
} // namespace af
