// An addition is a reusable array, evaluated at every lattice site.
// Terms in each output always denote a disjoint partition of its target.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <string>
#include <tuple>
#include <unordered_map>
#include <utility>
#include <vector>

namespace af {
using namespace std;
struct Point {
    int x, y, z;
    auto key() const { return tie(x,y,z); }
    bool operator==(Point q) const { return key()==q.key(); }
    bool operator<(Point q) const { return key()<q.key(); }
    Point operator-(Point q) const { return {x-q.x,y-q.y,z-q.z}; }
    int dist() const { return abs(x)+abs(y)+abs(z); }
};
ostream& operator<<(ostream& os, Point p) {
    return os << p.x << ',' << p.y << ',' << p.z;
}
struct Term {
    int row, id;
    Point p;
    bool operator<(Term q) const { return tie(row,id,p)<tie(q.row,q.id,q.p); }
};
struct Op {
    int a, b;
    Point d;
    bool operator==(Op q) const { return a==q.a && b==q.b && d==q.d; }
    bool operator<(Op q) const { return tie(a,b,d)<tie(q.a,q.b,q.d); }
};
struct Hash {
    size_t operator()(const Op& o) const {
        uint64_t h=unsigned(o.a)*0xb9923457ull+unsigned(o.b);
        for (int i:{o.d.x,o.d.y,o.d.z}) h=(h^unsigned(i))*0x9e3779b97f4a7c15ull;
        return h^(h>>32);
    }
};
using Terms=vector<Term>;
using Edge=pair<int,int>;
struct Action {
    Op op;
    vector<Edge> edges;
    int raw=0, rows=0;
    int size() const { return int(edges.size()); }
    int gain() const { return size()-1; }
};
using Actions=vector<Action>;
struct Meter {
    int64_t states=0, pairs=0, candidates=0, predictions=0, completions=0;
};
struct State {
    string name;
    int rows=0;
    Terms terms;
    vector<Op> ops;
    int cost() const { return int(ops.size()+terms.size())-rows; }
};
bool read(istream& is,State& s) {
    s=State{};
    if (!(is>>s.name)) return false;
    if(s.name.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.")!=string::npos)
        throw runtime_error("invalid task id");
    if(!(is>>s.rows)||s.rows<1||s.rows>512) throw runtime_error("bad row count");
    for(int r=0;r<s.rows;r++) {
        int n;
        if(!(is>>n)||n<1||n>4096||n+s.terms.size()>8192) throw runtime_error("bad footprint size");
        for(int i=0;i<n;++i){
            Point p;
            if(!(is>>p.x>>p.y>>p.z)) throw runtime_error("truncated point");
            for(int x:{p.x,p.y,p.z}) if(x < -1000000||x>1000000) throw runtime_error("coordinate outside range");
            s.terms.push_back({r,0,p});
        }
    }
    sort(s.terms.begin(),s.terms.end());
    for(size_t i=1;i<s.terms.size();i++) if(!(s.terms[i-1]<s.terms[i]))
        throw runtime_error("duplicate point");
    return true;
}
// Candidate occurrences are edges in a disjoint union of paths. Different
// operand names make them disjoint already. Equal names orient an edge
// along the lex-positive displacement, so taking the first available edge
// in source order gives a maximum matching.
Actions actions(const State& s,Meter& meter) {
    const auto& t=s.terms;
    int n=int(t.size());
    meter.states++;
    struct Occ { Op op; Edge first; int idx; };
    unordered_map<Op,int,Hash> index;
    index.reserve(n*4);
    vector<Occ> groups;
    Actions a;
    for(int i=0;i<n;i++) for(int j=i+1;j<n&&t[i].row==t[j].row;j++){
        ++meter.pairs;
        Op key{t[i].id,t[j].id,t[j].p-t[i].p};
        auto entry=index.emplace(key,int(groups.size()));
        if(entry.second) groups.push_back({key,{i,j},-1});
        else {
            auto& g=groups[entry.first->second];
            if(g.idx<0) {
                g.idx=int(a.size());
                a.push_back({key,{g.first}});
            }
            a[g.idx].edges.emplace_back(i,j);
        }
    }
    vector<int> used(n,-1);
    int stamp=0;
    for(auto& k:a) {
        k.raw=k.size();
        int count=0, prev=-1;
        ++stamp;
        for(auto e:k.edges) {
            if(used[e.first]==stamp||used[e.second]==stamp) continue;
            k.edges[count++]=e;
            used[e.first]=used[e.second]=stamp;
            if(t[e.first].row!=prev) {prev=t[e.first].row; k.rows++;}
        }
        k.edges.resize(count);
    }
    a.erase(remove_if(a.begin(),a.end(),[](const Action& k){return k.size()<2;}),a.end());
    sort(a.begin(),a.end(),[](const Action& u,const Action& v){
        if(u.size()!=v.size()) return u.size()>v.size();
        if(u.raw!=v.raw) return u.raw>v.raw;
        if(u.op.d.dist()!=v.op.d.dist()) return u.op.d.dist()<v.op.d.dist();
        return u.op<v.op;
    });
    meter.candidates+=a.size();
    return a;
}
State apply_action(const State& s,const Action& k) {
    State b{s.name,s.rows,{},s.ops};
    b.ops.push_back(k.op);
    b.terms.reserve(s.terms.size()-k.size());
    vector<char> used(s.terms.size());
    for(auto e:k.edges) {
        const auto& t=s.terms[e.first];
        b.terms.push_back({t.row,int(b.ops.size()),t.p});
        used[e.first]=used[e.second]=1;
    }
    for(size_t i=0;i<s.terms.size();i++) if(!used[i]) b.terms.push_back(s.terms[i]);
    sort(b.terms.begin(),b.terms.end());
    return b;
}
// The final reduction is balanced within each output. The accumulated
// offset stays at its leftmost operand. Every op reads two earlier arrays.
void finish(State& s) {
    Terms roots;
    for(int r=0;r<s.rows;r++) {
        Terms layer;
        for(auto t:s.terms) if(t.row==r) layer.push_back(t);
        while(layer.size()>1) {
            Terms next;
            for(size_t j=0;j<layer.size();j+=2) {
                auto t=layer[j];
                if(j+1<layer.size()) {
                    auto u=layer[j+1];
                    s.ops.push_back({t.id,u.id,u.p-t.p});
                    t.id=int(s.ops.size());
                }
                next.push_back(t);
            }
            layer.swap(next);
        }
        roots.push_back(layer.at(0));
    }
    s.terms=roots;
}
void emit(const State& s,const Meter& m) {
    cout<<"{\"task\":\""<<s.name<<"\",\"ops\":[";
    bool first=true;
    for(auto o:s.ops) {
        if(!first) cout<<',';
        first=false;
        cout<<'['<<o.a<<','<<o.b<<','<<o.d<<']';
    }
    cout<<"],\"out\":[";
    first=true;
    for(auto t:s.terms) {
        if(!first) cout<<',';
        first=false;
        cout<<'['<<t.id<<','<<t.p<<']';
    }
    cout<<"],\"states\":"<<m.states<<",\"pairs\":"<<m.pairs
        <<",\"candidates\":"<<m.candidates<<",\"predictions\":"<<m.predictions
        <<",\"completions\":"<<m.completions<<"}\n";
}
} // namespace af
