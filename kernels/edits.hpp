// Static sensitivity index for the two equivalent learned charge programs.
// Input IDs are topological, so every parent precedes its children.
// Each query is relative to the original forest and leaves the index immutable.
#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <stdexcept>
#include <vector>

namespace af {
using std::vector;
using Ints=vector<int>;
using Byte=std::uint8_t;
inline void require(bool ok,const char *what) {
    if(!ok) throw std::invalid_argument(what);
}

struct Program {
    // Binary truth table by population, unary map and charge table.
    std::array<int,3> op;
    std::array<int,2> unary,cost;
    int absorber() const {
        for(int a:{0,1}) {
            int e=1-a;
            if(op[a]==a && op[a+1]==a && op[e]==0 && op[e+1]==1 &&
               unary[e]==a && unary[a]==e && cost[a]==0 && cost[e]==1)
                return a;
        }
        throw std::invalid_argument("state table lacks a certified charge compilation");
    }
};

inline void validate(const Ints &parent) {
    require(!parent.empty() && parent.size()<=(1u<<28),"forest size");
    for(int u=0;u<int(parent.size());++u) require(parent[u]>=-1 && parent[u]<u,"parent order");
}

// Euler-tour depth is a +/-1 sequence. Within block minima are tabulated by
// sign string. A sparse table over the block minima is linear in total size.
class Ancestors {
    Ints first,last,level,tour,type,logs;
    vector<Ints> outer;
    vector<Byte> inner;
    int w=1;

    int shallower(int i,int j) const {
        int x=level[tour[i]],y=level[tour[j]];
        return x==y?std::max(i,j):(x<y?i:j);
    }
    int loc(int l,int r) const {
        int b=l/w;
        return b*w+inner[(type[b]*w+l%w)*w+r%w];
    }
public:
    explicit Ancestors(const Ints &p) {
        validate(p);
        int n=int(p.size());
        first.resize(n+1);last.resize(n+1);level.resize(n+1);
        Ints head(n+1,-1),next(n);
        for(int v=n-1;v>=0;--v) {
            int u=p[v]<0?n:p[v];
            next[v]=head[u];
            head[u]=v;
        }
        // An extra sentinel joins roots for LCA only. It emits no charge.
        int v=n;
        tour.reserve(2*n+1);
        tour.push_back(n);
        while(true) {
            if(head[v]!=-1) {
                int u=head[v];head[v]=next[u];
                first[u]=int(tour.size());level[u]=level[v]+1;
                v=u;
            } else {
                last[v]=int(tour.size())-1;
                if(v==n) break;
                v=p[v]<0?n:p[v];
            }
            tour.push_back(v);
        }
        int len=int(tour.size()),lg=0;
        while((1<<(lg+1))<=len) ++lg;
        w=std::max(1,lg/2);
        int m=(len+w-1)/w;
        type.resize(m);
        outer.emplace_back(m);
        for(int b=0;b<m;++b) {
            int begin=b*w,best=begin;
            for(int j=begin+1;j<std::min(begin+w,len);++j) {
                if(level[tour[j]]>level[tour[j-1]]) type[b]|=1<<(j-begin-1);
                best=shallower(best,j);
            }
            outer[0][b]=best;
        }
        int kinds=1<<(w-1);
        inner.resize(kinds*w*w);
        for(int code=0;code<kinds;++code) {
            for(int l=0;l<w;++l) {
                int height=0,low=0,best=l;
                for(int r=l;r<w;++r) {
                    if(r!=l) height+=(code&(1<<(r-1)))?1:-1;
                    if(height<=low) {low=height;best=r;}
                    inner[(code*w+l)*w+r]=Byte(best);
                }
            }
        }
        logs.resize(m+1);
        for(int b=2;b<=m;++b) logs[b]=logs[b/2]+1;
        for(int j=1;(1<<j)<=m;++j) {
            outer.emplace_back(m-(1<<j)+1);
            for(int b=0;b+(1<<j)<=m;++b)
                outer[j][b]=shallower(outer[j-1][b],outer[j-1][b+(1<<(j-1))]);
        }
    }
    bool before(int a,int b) const {return first[a]<first[b];}
    bool ancestor(int a,int b) const {return first[a]<=first[b] && first[b]<=last[a];}
    int depth(int u) const {return level[u];}
    int rightmost(int a,int b) const {
        int i=first[a],j=first[b];
        if(i>j) std::swap(i,j);
        int x=i/w,y=j/w;
        if(x==y) return loc(i,j);
        int best=shallower(loc(i,(x+1)*w-1),loc(y*w,j));
        if(y-x>1) {
            int k=logs[y-x-1];
            best=shallower(best,shallower(outer[k][x+1],outer[k][y-(1<<k)]));
        }
        return best;
    }
    int join(int a,int b) const {return tour[rightmost(a,b)];}
    int towards(int u,int v) const {
        require(u!=v && ancestor(u,v),"strict ancestor required");
        // The tour step after the last visit to u before v enters the
        // unique child subtree of u which contains v.
        return tour[rightmost(u,v)+1];
    }
    std::size_t payload() const {
        std::size_t t=first.size()+last.size()+level.size()+tour.size()+type.size()+logs.size();
        for(const auto &row:outer) t+=row.size();
        return t*sizeof(int)+inner.size();
    }
};

class Index {
    Ints p,hits,run;
    Ancestors a;
    int optimum=0;
    struct Frame {
        int parent=-1;
        int delta=0;
        bool blocked=false;
    };
    void valid(int u) const {
        require(u>=0 && u<int(p.size()) && p[u]>=0,"expected nonroot child ID");
    }
public:
    explicit Index(const Ints &parent,const Program &model):
        p(parent),hits(p.size()),run(p.size()),a(p) {
        int mark=model.absorber();
        for(int v=int(p.size())-1;v>=0;--v) {
            int state=model.unary[hits[v]?mark:1-mark];
            optimum+=model.cost[state];
            if(p[v]>=0) hits[p[v]]+=int(state==mark);
        }
        for(int v=0;v<int(p.size());++v) {
            int u=p[v];
            if(u>=0 && hits[u]==int(!hits[v])) run[v]=run[u]+1;
        }
    }
    int base() const {return optimum;}
    int single(int v) const {
        valid(v);
        return optimum-int(!hits[v] && (run[v]&1));
    }
    std::size_t payload() const {
        return (p.size()+hits.size()+run.size())*sizeof(int)+a.payload();
    }

    // All dynamic storage is per call. Duplicate restrictions are idempotent.
    int query(const Ints &banned) const {
        if(banned.empty()) return optimum;
        if(banned.size()==1) return single(banned[0]);
        int sentinel=int(p.size());
        auto order=[this](int x,int y){return a.before(x,y);};
        Ints keys{sentinel};
        keys.reserve(4*banned.size()+1);
        for(int v:banned) {
            valid(v);
            keys.push_back(v);
            keys.push_back(p[v]);
        }
        std::sort(keys.begin(),keys.end(),order);
        int size=int(keys.size());
        // Consecutive LCAs contain every branching point of this virtual tree.
        for(int i=1;i<size;++i) keys.push_back(a.join(keys[i-1],keys[i]));
        std::sort(keys.begin(),keys.end(),order);
        keys.erase(std::unique(keys.begin(),keys.end()),keys.end());
        int m=int(keys.size());
        vector<Frame> path(m);
        int top=0;
        for(int i=1;i<m;++i) {
            while(!a.ancestor(keys[top],keys[i])) top=path[top].parent;
            path[i].parent=top;
            top=i;
        }
        for(int v:banned) {
            auto j=std::lower_bound(keys.begin(),keys.end(),v,order)-keys.begin();
            if(!path[j].blocked) {
                path[j].blocked=true;
                // The parent is present even for adjacent or nested cuts.
                path[path[j].parent].delta-=int(!hits[v]);
            }
        }
        int total=optimum;
        for(int i=m-1;i>0;--i) {
            int v=keys[i],k=path[i].parent;
            int change=int(hits[v]+path[i].delta==0)-int(hits[v]==0);
            if(!change) continue;
            int gap=a.depth(v)-a.depth(keys[k])-1;
            int span=path[i].blocked?0:std::min(gap,run[v]);
            // The toggled vertex and span strict ancestors contribute alternating
            // opposite charge differences. Even path lengths cancel entirely.
            if(!(span&1)) total-=change;
            if(!path[i].blocked && k && span==gap)
                path[k].delta+=(span&1)?-change:change;
        }
        return total;
    }
};
} // namespace af
