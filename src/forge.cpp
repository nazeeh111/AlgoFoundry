#include "state.hpp"
#include <fstream>
#include <random>
#include <iomanip>

namespace af {
using Features=vector<double>;
// Predicates and statistics are coordinate free. Positions enter only
// through equality of a translation and deterministic enumeration order.
Features describe(const State& s,const Action& k,const State& b,const Actions& a,int max_n) {
    const double n=s.terms.size(), m=b.terms.size(), h=k.size();
    vector<int> degree(m), best(m), count(b.ops.size()+1);
    for(auto t:b.terms) ++count[t.id];
    double gains=0, sum2=0, sum3=0, fresh=0, fresh2=0, across=0, over=0;
    int new_id=int(b.ops.size());
    for(auto& c:a) {
        double v=c.gain();
        gains+=v; sum2+=v*v; sum3+=v*v*v;
        if(c.op.a==new_id||c.op.b==new_id) {
            fresh+=v; fresh2=max(fresh2,v);
        }
        if(c.rows>1) across+=v;
        over+=c.raw-c.size();
        for(auto e:c.edges) for(auto i:{e.first,e.second}) {
            degree[i]++;
            best[i]=max(best[i],c.gain());
        }
    }
    double singles=0, mass2=0, live=0, unlinked=0, leaf=0, bm=0, dv=0, dv2=0;
    for(int v:count) {
        singles+=v==1; live+=v>0;
        mass2+=double(v)*v;
    }
    for(size_t i=0;i<degree.size();i++) {
        unlinked+=degree[i]==0;
        leaf+=degree[i]==1;
        bm+=best[i]; dv+=degree[i]; dv2+=double(degree[i])*degree[i];
    }
    double top=a.empty()?0:a.front().gain();
    auto topg=[&](size_t i){return i<a.size()?a[i].gain()/n:0.;};
    return {h/max_n,(h-1)/n,h/n,h/k.raw,k.rows/h,double(k.op.a==k.op.b),
            double(k.op.a==0),double(k.op.b==0),double(s.rows)/n,
            log2(n)/10.,double(b.cost())/n,singles/n,live/n,mass2/(n*n),
            unlinked/n,leaf/n,bm/(n*n),dv/(n*n),dv2/(n*n*n),
            gains/(n*n),sum2/(n*n*n),sum3/(n*n*n*n),fresh/(n*n),fresh2/n,
            across/(n*n),over/(n*n),top/n,topg(1),topg(2),topg(3),
            (top+h-1)/n,double(a.size())/(n*n)};
}
constexpr int dim=32, width=32;
constexpr double unit=4096.;
struct Model {
    array<array<double,dim>,width> W{};
    array<double,width> bias{},v{};
    void load(string path) {
        ifstream f(path);
        string magic;
        if(!(f>>magic)||magic!="AF1") throw runtime_error("missing or unknown weights");
        for(auto& r:W) for(auto& x:r) f>>x;
        for(auto& x:bias) f>>x;
        for(auto& x:v) f>>x;
        if(!f) throw runtime_error("truncated checkpoint");
    }
    double operator()(const Features& x) const {
        double y=0;
        for(int j=0;j<width;j++) {
            double z=bias[j];
            for(int i=0;i<dim;i++) z+=W[j][i]*x[i];
            y+=v[j]*max(0.,z);
        }
        return y;
    }
};
struct Options {
    string policy="greedy", teacher="greedy";
    int width=10, attempts=1;
    double temp=0.30;
    uint32_t seed=1;
    bool labels=false;
    Model model;
};
struct Trial { State b; Actions a; Features x; double score=0; };
vector<Trial> proposals(const State& s,const Actions& a,const Options& opt,Meter& meter) {
    vector<Trial> trials;
    for(int i=0;i<min(opt.width,int(a.size()));i++) {
        State b=apply_action(s,a[i]);
        Actions next=actions(b,meter);
        auto x=describe(s,a[i],b,next,a.front().size());
        for(double& val:x) val=round(val*unit)/unit;
        trials.push_back({std::move(b),std::move(next),std::move(x)});
    }
    return trials;
}
int rollout(State b,Actions a,Meter& m) {
    while(!a.empty()) {
        b=apply_action(b,a.front());
        a=actions(b,m);
    }
    m.completions++;
    return b.cost();
}
double uniform01(mt19937& gen) {return (double(gen())+.5)/4294967296.;}
double gumbel(mt19937& gen) {return -log(-log(uniform01(gen)));}
void examples(const State& s,const vector<Trial>& p,const vector<int>& costs) {
    cout<<"{\"task\":\""<<s.name<<"\",\"step\":"<<s.ops.size()<<",\"costs\":[";
    for(size_t i=0;i<costs.size();i++) cout<<(i?",":"")<<costs[i];
    cout<<"],\"x\":[";
    for(size_t i=0;i<p.size();i++){
        cout<<(i?",[":"[");
        for(size_t j=0;j<p[i].x.size();j++) cout<<(j?",":"")<<int(p[i].x[j]*unit);
        cout<<']';
    }
    cout<<"]}\n";
}
State solve(State s,const Options& opt,mt19937& gen,Meter& m,int attempt) {
    Actions a=actions(s,m);
    while(!a.empty()) {
        if(a.size()==1 || (!opt.labels&&(opt.policy=="greedy"||opt.policy=="raw"||opt.policy=="random"))) {
            int idx=0;
            if(opt.policy=="random") idx=int(gen()%min(int(a.size()),opt.width));
            if(opt.policy=="raw") for(int i=1;i<int(a.size());i++) if(a[i].raw>a[idx].raw) idx=i;
            if(attempt&&opt.policy=="greedy") {
                double val=-1e30;
                for(int i=0;i<min(int(a.size()),opt.width);i++) {
                    double score=log(double(a[i].size()))+opt.temp*gumbel(gen);
                    if(score>val){val=score;idx=i;}
                }
            }
            s=apply_action(s,a[idx]);
            a=actions(s,m);
            continue;
        }
        auto p=proposals(s,a,opt,m);
        vector<int> costs;
        double max_score=-1e30;
        int idx=0;
        for(int i=0;i<int(p.size());i++) {
            auto& z=p[i];
            double score=0;
            if(opt.labels||opt.policy=="rollout") costs.push_back(rollout(z.b,z.a,m));
            if(opt.policy=="net"){score=opt.model(z.x);++m.predictions;}
            else if(opt.policy=="look") score=a[i].gain()+(z.a.empty()?0:z.a.front().gain());
            else if(opt.policy=="rollout") score=-costs.back();
            else if(opt.policy=="greedy") score=log(double(a[i].size()));
            else throw runtime_error("unknown policy");
            if(attempt) score+=opt.temp*gumbel(gen);
            if(score>max_score) {max_score=score;idx=i;}
        }
        if(opt.labels) {
            examples(s,p,costs);
            double explore=uniform01(gen);
            if(explore<.25) idx=int(gen()%p.size());
            else if(explore<.50) idx=int(min_element(costs.begin(),costs.end())-costs.begin());
        }
        s=std::move(p[idx].b);
        a=std::move(p[idx].a);
    }
    m.completions++;
    finish(s);
    return s;
}
int run(int argc,char**argv) {
    Options opt;
    string path;
    for(int i=1;i<argc;i++) {
        string key=argv[i];
        if(key=="--labels"){opt.labels=true;continue;}
        if(++i>=argc) throw runtime_error("missing argument");
        string val=argv[i];
        if(key=="--policy") opt.policy=val;
        else if(key=="--width") opt.width=stoi(val);
        else if(key=="--attempts") opt.attempts=stoi(val);
        else if(key=="--seed") opt.seed=uint32_t(stoul(val));
        else if(key=="--temp") opt.temp=stod(val);
        else if(key=="--weights") path=val;
        else throw runtime_error("unknown flag "+key);
    }
    if(opt.width<1||opt.width>128||opt.attempts<1||opt.attempts>10000) throw runtime_error("bad search budget");
    if(opt.policy=="net") opt.model.load(path);
    State root;
    while(read(cin,root)) {
        uint32_t seed=opt.seed;
        for(unsigned char c:root.name) seed=(seed^c)*16777619u;
        mt19937 gen(seed);
        Meter m;
        State best;
        for(int i=0;i<opt.attempts;i++) {
            State s=solve(root,opt,gen,m,i);
            if(!i||s.cost()<best.cost()) best=std::move(s);
        }
        if(!opt.labels) emit(best,m);
        else cerr<<root.name<<' '<<m.states<<' '<<m.pairs<<' '<<m.completions<<'\n';
    }
    return 0;
}
} // namespace af
int main(int argc,char** argv) {
    try {return af::run(argc,argv);}
    catch(std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
