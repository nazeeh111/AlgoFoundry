// The neural proposer sees an anonymous hypergraph. An input vertex is
// a still-unreduced entry. Each matching is one possible contraction.
// Equal footprints share an embedding, even across opposite orientations.
#pragma once
#include "local.hpp"
#include <map>
namespace af {
struct Incidence {
    vector<vector<int>> groups;
    vector<int> alias,degree;
    explicit Incidence(const Node& q,Work& w) : degree(q.s.edges.size()) {
        map<vector<int>,int> known;
        for(const auto& a:q.f.moves) {
            vector<int> touched;
            for(auto [i,j]:a.matching) {touched.push_back(i);touched.push_back(j);}
            sort(touched.begin(),touched.end());
            w.enrich+=touched.size();
            auto it=known.emplace(touched,int(groups.size()));
            if(it.second){
                for(int i:touched) ++degree[i];
                groups.push_back(std::move(touched));
            }
            alias.push_back(it.first->second);
        }
    }
    void dump(const Proposals& ids) const {
        cout<<"\"g\":[";
        bool first=true;
        for(const auto& g:groups) {
            cout<<(first?"[":",["); first=false;
            for(size_t j=0;j<g.size();j++) cout<<(j?",":"")<<g[j];
            cout<<']';
        }
        cout<<"],\"ids\":[";
        for(size_t j=0;j<ids.size();j++) cout<<(j?",":"")<<alias[ids[j]];
        cout<<']';
    }
};
constexpr int CHANNELS=8, ROUNDS=2;
using Emb=array<double,CHANNELS>;
using Linear=array<Emb,CHANNELS>;
struct Round {
    Linear vertex,skip,action;
    Emb v_bias,v_scale,a_bias,a_scale;
};
struct GraphPolicy {
    Emb bias,scale,head;
    array<Round,ROUNDS> layers;
    double size_head;
    void load(const string& path) {
        ifstream f(path);
        string magic;
        if(!(f>>magic)||magic!="AF3") throw runtime_error("missing AF3 policy");
        auto val=[&]() {
            double x;
            if(!(f>>x)||!isfinite(x)||abs(x)>1e5) throw runtime_error("invalid AF3 parameter");
            return x;
        };
        auto row=[&](Emb& v){ for(auto& x:v) x=val(); };
        row(bias);row(scale);
        for(auto& t:layers) {
            for(auto mat:{&t.vertex,&t.skip,&t.action}) for(auto& r:*mat) row(r);
            row(t.v_bias); row(t.v_scale); row(t.a_bias); row(t.a_scale);
        }
        row(head);size_head=val();
        if(f>>magic) throw runtime_error("trailing weight");
    }
    static void add(Emb& a,const Emb& b) {
        for(int k=0;k<CHANNELS;k++) a[k]+=b[k];
    }
    static void project(Emb& a,const Emb& b,const Linear& l,double factor=1) {
        for(int i=0;i<CHANNELS;i++) {
            double val=b[i]*factor;
            for(int k=0;k<CHANNELS;k++) a[k]+=val*l[i][k];
        }
    }
    static void activate(Emb& a,const Emb& scale,double r) {
        for(int k=0;k<CHANNELS;k++) a[k]=tanh(a[k]+scale[k]*r);
    }
    vector<double> score(const Incidence& graph,Work& w) const {
        int n=int(graph.groups.size()),m=int(graph.degree.size());
        vector<Emb> z(n,bias);
        vector<double> sizes(n);
        for(int j=0;j<n;j++){
            sizes[j]=log2(graph.groups[j].size()*.25);
            activate(z[j],scale,sizes[j]);
        }
        for(auto& t:layers){
            vector<Emb> v(m);
            for(int j=0;j<n;j++) for(auto i:graph.groups[j]) add(v[i],z[j]);
            for(int i=0;i<m;i++) if(graph.degree[i]){
                Emb y=t.v_bias;
                project(y,v[i],t.vertex,1./graph.degree[i]);
                activate(y,t.v_scale,log2(graph.degree[i]));
                v[i]=y;
            }
            for(int j=0;j<n;j++) {
                Emb a=t.a_bias,mean{};
                for(int i:graph.groups[j]) add(mean,v[i]);
                project(a,z[j],t.skip);
                project(a,mean,t.action,1./graph.groups[j].size());
                activate(a,t.a_scale,sizes[j]);
                z[j]=a;
            }
        }
        vector<double> scores(n);
        for(int j=0;j<n;j++) {
            double x=size_head*sizes[j];
            for(int k=0;k<CHANNELS;k++) x+=head[k]*z[j][k];
            scores[j]=round(1e6*x)/1e6;
        }
        w.meter.predictions+=n;
        return scores;
    }
};
} // namespace af
