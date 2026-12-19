#pragma once
#include "factor.hpp"
namespace af {
constexpr int D=48,H=48;
using Vector=array<double,D>;
using Proposals=vector<int>;

// One weight vector for both directions. No raw coordinates, names, or
// direction bits. The generator uses shifts and identifiers to break ties.
struct Policy {
    array<Vector,H> matrix{};
    array<double,H> bias{},head{};
    void load(const string& path) {
        ifstream f(path);
        string magic;
        if(!(f>>magic)||magic!="AF2") throw runtime_error("missing AF2 policy");
        auto read_float=[&]() {
            double x;
            if(!(f>>x)||!isfinite(x)||abs(x)>1e6) throw runtime_error("invalid weight");
            return x;
        };
        for(auto& row:matrix) for(double& x:row) x=read_float();
        for(double& x:bias) x=read_float();
        for(double& x:head) x=read_float();
        if(f>>magic) throw runtime_error("trailing weight");
    }
    double operator()(const Vector& x) const {
        double y=0;
        for(int j=0;j<H;j++) {
            double z=bias[j];
            for(int i=0;i<D;i++) z+=matrix[j][i]*x[i];
            y+=head[j]*max(0.,z);
        }
        return y;
    }
};
double lg(double x) {return log2(x+1)/8.;}
Vector profile(const Node& src,const Move& action,const Node& b,Work& w) {
    const auto& f=b.f;
    const auto& before=src.f;
    double n=double(src.s.edges.size()),h=action.size(),g=h-1;
    double k=double(b.s.edges.size()),best=before.moves.front().size();
    double gains=0, squares=0, cube=0, over=0, same=0, peak=0, mass=0;
    double new_id=action.reverse?b.s.nrow()-1:b.s.ncol()-1;
    double top[4]={};
    for(auto& u:f.moves) {
        double v=u.gain();
        gains+=v; squares+=v*v; cube+=v*v*v; over+=u.raw-u.size();
        if(u.reverse==action.reverse) {
            same+=v;
            if(u.pair.a==new_id||u.pair.b==new_id) {
                peak=max(peak,v); mass+=v;
            }
        }
    }
    w.enrich+=f.moves.size()+b.s.edges.size();
    for(size_t i=0;i<4&&i<f.moves.size();i++) top[i]=f.moves[i].gain();
    double leaf=0,weak=0,deg=0,deg2=0,strength=0,reciprocal=0,dead=0,covered=0;
    for(size_t i=0;i<b.s.edges.size();i++) {
        double d=f.degree[i],v=f.strongest[i];
        deg+=d; deg2+=d*d; strength+=v; reciprocal+=1/(1+d);
        leaf+=d==1; weak+=v==1;
        if((action.reverse?b.s.edges[i].row:b.s.edges[i].id)==new_id) {
            dead+=d==0; covered+=v;
        }
    }
    double stranded=before.active-h-f.active;
    Vector x={
        // local immediate savings and exposure
        h/best,g/n,lg(h),h/action.raw,double(action.contexts)/h,
        double(action.pair.a==action.pair.b),lg(n),lg(n/h),
        // distribution of residual components and disposable incidences
        (g+f.cap)/n,lg(f.cap),f.active/k,f.largest/k,f.parts/k,
        stranded/n,lg(max(0.,stranded)),double(f.active==0),
        // survival near the newly introduced label
        dead/h,covered/(h*n),peak/h,lg(peak),lg(mass),mass/(1+gains),
        // residual incidence graph
        leaf/k,weak/k,deg/(k*k),deg2/(k*k*k),strength/(k*k),reciprocal/k,
        lg(strength/k),lg(deg/k),
        // frequency profile across both directions
        lg(f.moves.size()),lg(f.witnesses),lg(gains),lg(squares),lg(cube),
        same/(1+gains),over/(1+gains),squares/(1+gains*gains),
        top[0]/n,top[1]/n,top[2]/n,top[3]/n,
        lg(top[0]),lg(top[1]),lg(g+top[0]),(g+top[0])/n,
        double(f.witnesses)/(1+before.witnesses),double(f.cap)/(1+before.cap)
    };
    for(double& z:x) z=round(z*4096)/4096.;
    return x;
}
// The shortlist is kept independent of all weights.
Proposals shortlist(const Node& q,int width) {
    Proposals a;
    const auto& moves=q.f.moves;
    bool scalar=q.s.nrow()==1&&q.s.ncol()==1;
    for(size_t i=0;i<moves.size()&&int(a.size())<width;++i) {
        if(scalar&&moves[i].reverse!=moves[0].reverse) continue;
        a.push_back(int(i));
    }
    return a;
}
double uniform(mt19937& rng) {return (double(rng())+.5)/4294967296.;}
double noise(mt19937& rng){return -log(-log(uniform(rng)));}
} // namespace af
