// Exact interaction rows from the numeric model. Requires parent IDs in
// topological order. The two sweeps need no degree bound or child arrays.
#pragma once
#include "edits.hpp"
#include "interaction_weights.hpp"

namespace af {
using Scalar=std::int64_t;
using Values=std::vector<Scalar>;

struct MatrixRows {
    Values first,mixed;
    explicit MatrixRows(int n):first(n),mixed(n) {}
    bool operator==(const MatrixRows &r) const {return first==r.first && mixed==r.mixed;}
};

inline void valid_rows(const Ints &p,const Ints &w) {
    require(!p.empty() && p.size()==w.size() && p.size()<=10000000,"invalid array lengths");
    for(int v=0;v<int(p.size());++v) {
        require(-1<=p[v] && p[v]<v,"invalid topological parent");
        require(p[v]!=-1 || w[v]==0,"weight at a root");
        require(-1000000<=w[v] && w[v]<=1000000,"weight out of range");
    }
}

// D holds a number and the coefficient of t, with t^2=0. The scalar
// component is a bit. Every linear term is bounded by the sum of absolute
// weights on the contributing side. The generator checks closure.
struct RowsProgram {
    struct D {Scalar x=0,dx=0;};
    static D multiply(D a,D b) {
        constexpr Scalar s=Projected::branch;
        return {a.x+b.x+s*a.x*b.x,(1+s*b.x)*a.dx+(1+s*a.x)*b.dx};
    }
    static D extend(D a,int w) {
        constexpr Scalar r=Projected::path;
        Scalar value=1+r*a.x;
        return {value,r*a.dx+w*value};
    }
    static std::size_t scratch(int n) {return 2*std::size_t(n)*sizeof(D);}
    static MatrixRows run(const Ints &p,const Ints &w) {
        valid_rows(p,w);
        constexpr Scalar b=Projected::edge,d=Projected::pair,r=Projected::path;
        const int n=int(p.size());
        MatrixRows result(n);
        vector<D> inside(n),side(n);
        for(int v=n-1;v>=0;--v) if(p[v]>=0) {
            int u=p[v];
            side[v]=inside[u]; // higher-ID siblings
            inside[u]=multiply(inside[u],extend(inside[v],w[v]));
        }
        for(int v=0;v<n;++v) if(p[v]>=0) {
            int u=p[v];
            // side[u] is the parent-side factor plus lower-ID siblings.
            D a=inside[v],z=multiply(side[v],side[u]);
            result.first[v]=b+d*(a.x+z.x+r*a.x*z.x);
            result.mixed[v]=d*((1+r*z.x)*a.dx+(1+r*a.x)*z.dx);
            side[u]=multiply(side[u],extend(a,w[v]));
            side[v]=extend(z,w[v]); // reuse the now-consumed prefix slot
        }
        return result;
    }
};
}
