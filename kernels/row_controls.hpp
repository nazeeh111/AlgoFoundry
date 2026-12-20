// Alternative direct matching methods, without the trained parameters.
#pragma once
#include "interaction.hpp"

namespace af {
struct CountsSweep {
    struct Aggregate {
        Scalar all=0,through=0;
        int active=0;
        int bit() const {return active==0;}
        Scalar change() const {return active==0?-all:(active==1?-through:0);}
        void update(const Aggregate &part,int w,int sign) {
            int b=part.bit();
            Scalar flow=sign*(w*b+part.change());
            active+=sign*b;
            all+=flow;
            through+=flow*b;
        }
    };
    static std::size_t scratch(int n) {return std::size_t(n)*sizeof(Aggregate);}
    static MatrixRows run(const Ints &p,const Ints &w) {
        valid_rows(p,w);
        int n=int(p.size());
        vector<Aggregate> agg(n);
        MatrixRows result(n);
        for(int v=n-1;v>=0;--v) if(p[v]>=0) agg[p[v]].update(agg[v],w[v],1);
        for(int v=0;v<n;++v) if(p[v]>=0) {
            Aggregate other=agg[p[v]];
            other.update(agg[v],w[v],-1);
            result.first[v]=other.bit()*agg[v].bit();
            result.mixed[v]=other.change()*agg[v].bit()+other.bit()*agg[v].change();
            agg[v].update(other,w[v],1);
        }
        return result;
    }
};

// Recompute all first differences after each individual restriction. The
// resulting columns give all pair effects without a cubic traversal.
struct Columns {
    static std::size_t scratch(int n) {return std::size_t(n)*(sizeof(int)+sizeof(Scalar));}
    static MatrixRows run(const Ints &p,const Ints &w) {
        valid_rows(p,w);
        int n=int(p.size());
        MatrixRows result(n);
        Values after(n);
        Ints hits(n);
        auto singles=[&](int omit,Values &x){
            std::fill(hits.begin(),hits.end(),0);
            for(int v=n-1;v>=0;--v) if(p[v]>=0 && v!=omit && !hits[v]) ++hits[p[v]];
            for(int v=0;v<n;++v) if(p[v]>=0 && v!=omit) {
                int from_below=int(!hits[v]);
                int from_above=int(hits[p[v]]==from_below);
                x[v]=from_below*from_above;
                hits[v]+=from_above;
            }
        };
        singles(-1,result.first);
        for(int v=0;v<n;++v) if(p[v]>=0) {
            singles(v,after);
            for(int i=0;i<n;++i) if(i!=v) result.mixed[i]+=w[v]*(result.first[i]-after[i]);
        }
        return result;
    }
};
}
