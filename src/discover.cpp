#include "graph.hpp"
#include <ctime>
#include <iomanip>
#include <memory>
#include <set>

namespace af {
struct Config {
    Direction side=BOTH;
    string policy="greedy",teacher="greedy";
    Policy model;
    GraphPolicy graph;
    int width=8, budget=0, attempts=1, beam=4;
    uint32_t seed=7;
    double temp=.25, sample=1.;
    bool labels=false, audit=false, rebuild=false, timeline=false;
};
struct Stop {};
struct Fork {
    int visits=0, best=0;
    double mean=0;
    vector<unique_ptr<Fork>> children;
    void observe(int cost) {
        if(!visits||cost<best) best=cost;
        mean+=(cost-mean)/++visits;
    }
};
struct Engine {
    const Config& cfg;
    Work w;
    int cap;
    mt19937 rng;
    vector<array<int,8>> path, best_path;
    vector<pair<int,int>> curve;
    Problem best;
    clock_t start;
    int tries=0;
    vector<long long> times{0};
    vector<vector<array<int,8>>> history;
    using Key=array<int,6>;
    struct Option {Key key;double prior;};
    struct Decision {vector<Option> options; int choice;};
    vector<Decision> current, elite;
    map<Key,double> adapted;
    long long elapsed() const {return llround(1e6*double(clock()-start)/CLOCKS_PER_SEC);}
    int adapt_pick(const Node& q,const Proposals& ids){
        Decision d{{},0};
        double best_score=-1e30;
        for(int i=0;i<int(ids.size());i++){
            auto& a=q.f.moves[ids[i]];
            auto& p=a.pair;
            Key key={int(a.reverse),p.a,p.b,p.d.x,p.d.y,p.d.z};
            double prior=4.*log(double(a.size()));
            d.options.push_back({key,prior});
            double value=prior+adapted[key]+(tries?noise(rng):0.);
            if(value>best_score) {best_score=value;d.choice=i;}
        }
        current.push_back(std::move(d));
        return current.back().choice;
    }
    void adapt(){
        // The incumbent history can include newly created identifiers.
        if(!current.empty()&&path==best_path) elite=current;
        map<Key,double> delta;
        for(auto& d:elite){
            double mx=-1e30,sum=0;
            for(auto& a:d.options) mx=max(mx,adapted[a.key]+a.prior);
            for(auto& a:d.options) sum+=exp(adapted[a.key]+a.prior-mx);
            for(auto& a:d.options) delta[a.key]-=exp(adapted[a.key]+a.prior-mx)/sum;
            delta[d.options[d.choice].key]+=1.;
        }
        for(auto& [key,v]:delta) adapted[key]+=.55*v;
    }
    explicit Engine(const Problem& s,const Config& c)
        :cfg(c),cap(c.budget>0?1+c.budget*int(s.edges.size()):numeric_limits<int>::max()),
         rng(c.seed),best(s),start(clock()) {
        curve.emplace_back(1,s.cost());
    }
    void record(const Problem& p) {
        if(p.cost()<best.cost()) {
            best=p; best_path=path;
            curve.emplace_back(int(w.meter.states),p.cost());
            if(cfg.timeline) {
                history.push_back(path);
                times.push_back(elapsed());
            }
        }
    }
    Node expand(const Node& q,int idx){
        if(w.meter.states>=cap) throw Stop{};
        return child(q,idx,w,cfg.side,cfg.audit,cfg.rebuild);
    }
    void note(const Node& q,int idx) {
        auto& m=q.f.moves[idx];
        auto v=m.pair;
        path.push_back({int(m.reverse),v.a,v.b,v.d.x,v.d.y,v.d.z,m.size(),idx});
    }
    int tail(Node t,const string& how,bool track=false) {
        while(!t.f.moves.empty()) {
            if(how=="greedy") {
                if(track) note(t,0);
                t=expand(t,0);
                if(track) record(t.s);
            }
            else if(how=="graph"){
                double high=-1e30;
                int take=0;
                Incidence gr(t,w);
                auto values=cfg.graph.score(gr,w);
                for(int i:shortlist(t,cfg.width)){
                    double score=values[gr.alias[i]];
                    if(score>high){high=score;take=i;}
                }
                t=expand(t,take);
            }
            else if(how=="local"){
                double high=-1e30;
                int take=0;
                for(int i:shortlist(t,cfg.width)){
                    double score=cfg.model(local(t,t.f.moves[i],w));
                    ++w.meter.predictions;
                    if(score>high){high=score;take=i;}
                }
                t=expand(t,take);
            }
            else {
                auto ids=shortlist(t,cfg.width);
                double highest=-1e30;
                Node candidate=t;
                for(int i:ids) {
                    auto trial=expand(t,i);
                    double score=0;
                    if(how=="net") {
                        score=cfg.model(profile(t,t.f.moves[i],trial,w));
                        ++w.meter.predictions;
                    } else if(how=="look") {
                        score=-trial.s.cost()+(trial.f.moves.empty()?0:trial.f.moves[0].gain());
                    } else throw runtime_error("unknown continuation");
                    if(score>highest){highest=score; candidate=std::move(trial);}
                }
                t=std::move(candidate);
            }
        }
        ++w.meter.completions;
        return t.s.cost();
    }
    void example(const Node& q,const vector<Vector>& x,const vector<int>& costs,int picked) {
        cout<<"{\"task\":\""<<q.s.name<<"\",\"step\":"<<path.size()<<",\"take\":"<<picked
            <<",\"costs\":[";
        for(size_t i=0;i<costs.size();i++) cout<<(i?",":"")<<costs[i];
        cout<<"],\"x\":[";
        for(size_t i=0;i<x.size();i++){
            cout<<(i?",[":"[");
            for(int j=0;j<D;j++) cout<<(j?",":"")<<int(x[i][j]*4096);
            cout<<']';
        }
        cout<<"]}\n";
    }
    int uct(Fork& f,const Node& node,const Proposals& ids) {
        if(f.children.empty()) f.children.resize(ids.size());
        double high=-1e30;
        int pos=0;
        for(int i=0;i<int(ids.size());++i) {
            auto& p=f.children[i];
            if(!p) {p=make_unique<Fork>(); return i;}
            double prior=double(node.f.moves[ids[i]].size())/node.f.moves.front().size();
            double score=-.6*p->mean-.4*p->best+
                1.6*sqrt(log(1.+f.visits)/p->visits)+.5*prior/(p->visits+1);
            if(score>high){pos=i;high=score;}
        }
        return pos;
    }
    void attempt(Node q,Fork& root) {
        path.clear();current.clear();
        Fork* f=&root;
        vector<Fork*> lineage{f};
        bool branch=true;
        while(!q.f.moves.empty()) {
            auto ids=shortlist(q,cfg.width);
            int n=int(ids.size());
            string method=cfg.policy;
            int pos=0;
            bool teach=cfg.labels&&n>1&&(cfg.sample>=1||uniform(rng)<cfg.sample);
            if(method=="uct"){
                if(branch) {
                    pos=uct(*f,q,ids);
                    f=f->children[pos].get();
                    lineage.push_back(f);
                    branch=f->visits>0;
                } else method="greedy";
            }
            if(method=="adapt"){
                pos=adapt_pick(q,ids);
                note(q,ids[pos]);q=expand(q,ids[pos]);
            } else if(method=="graph"||method=="conflict") {
                Incidence gr(q,w);
                vector<double> values;
                if(method=="graph") values=cfg.graph.score(gr,w);
                else {
                    for(auto& group:gr.groups) {
                        double score=0;
                        for(int j:group) score+=gr.degree[j]-1;
                        values.push_back(group.size()*.5-1.-.99*score/(score+1.));
                    }
                }
                vector<int> costs;
                double high=-1e30;
                for(int i=0;i<n;i++){
                    double score=values[gr.alias[ids[i]]];
                    if(tries) score+=cfg.temp*noise(rng);
                    if(score>high){high=score;pos=i;}
                    if(teach) costs.push_back(tail(expand(q,ids[i]),cfg.teacher));
                }
                if(teach){
                    double u=uniform(rng);
                    if(u<.20) pos=int(rng()%n);
                    else if(u<.50) pos=int(min_element(costs.begin(),costs.end())-costs.begin());
                    cout<<"{\"task\":\""<<q.s.name<<"\",\"step\":"<<path.size()<<",\"take\":"<<pos
                        <<",\"costs\":[";
                    for(int i=0;i<n;i++) cout<<(i?",":"")<<costs[i];
                    cout<<"],\"score\":[";
                    for(int i=0;i<n;i++) cout<<(i?",":"")<<llround(values[gr.alias[ids[i]]]*1e6);
                    cout<<"],";
                    gr.dump(ids);
                    cout<<"}\n";
                }
                note(q,ids[pos]);q=expand(q,ids[pos]);
            } else if(method=="local"||method=="scarce") {
                vector<Vector> x;
                vector<int> costs;
                double high=-1e30;
                for(int i=0;i<n;i++){
                    const auto& a=q.f.moves[ids[i]];
                    x.push_back(local(q,a,w));
                    if(teach) costs.push_back(tail(expand(q,ids[i]),cfg.teacher));
                    double score;
                    if(method=="local"){
                        score=cfg.model(x.back()); ++w.meter.predictions;
                    } else score=log(double(a.size()))+x.back()[21];
                    if(tries) score+=cfg.temp*noise(rng);
                    if(score>high){high=score;pos=i;}
                }
                if(teach){
                    double u=uniform(rng);
                    if(u<.20) pos=int(rng()%n);
                    else if(u<.5) pos=int(min_element(costs.begin(),costs.end())-costs.begin());
                    example(q,x,costs,pos);
                }
                note(q,ids[pos]);
                q=expand(q,ids[pos]);
            } else if(!teach && (n==1||method=="uct"||method=="greedy"||method=="random"||method=="raw")) {
                if(method=="random") pos=int(rng()%n);
                if(method=="raw") {
                    for(int i=1;i<n;i++)
                        if(q.f.moves[ids[i]].raw>q.f.moves[ids[pos]].raw) pos=i;
                }
                if(method=="greedy"&&tries>0) {
                    double high=-1e30;
                    for(int i=0;i<n;i++) {
                        double score=log(double(q.f.moves[ids[i]].size()))+cfg.temp*noise(rng);
                        if(score>high){high=score;pos=i;}
                    }
                }
                note(q,ids[pos]);
                q=expand(q,ids[pos]);
            } else {
                vector<Node> options;
                vector<Vector> x;
                vector<int> costs;
                double high=-1e30;
                for(int i=0;i<n;i++){
                    const auto& move=q.f.moves[ids[i]];
                    Node b=expand(q,ids[i]);
                    if(teach||method=="net") x.push_back(profile(q,move,b,w));
                    if(method=="roll"&&!cfg.labels){
                        // A simulated continuation is a legal incumbent even
                        // when a later simulation exhausts the state budget.
                        size_t keep=path.size();
                        note(q,ids[i]);
                        record(b.s);
                        costs.push_back(tail(b,cfg.teacher,true));
                        path.resize(keep);
                    } else if(teach) costs.push_back(tail(b,cfg.teacher));
                    double score;
                    if(method=="net"){score=cfg.model(x.back()); ++w.meter.predictions;}
                    else if(method=="look") score=move.gain()+(b.f.moves.empty()?0:b.f.moves.front().gain());
                    else if(method=="cap") score=move.gain()+b.f.cap;
                    else if(method=="mass") score=move.gain()+log2(1.+b.f.witnesses);
                    else if(method=="roll") score=-costs.back();
                    else if(method=="greedy") score=log(double(move.size()));
                    else throw runtime_error("unknown policy");
                    if(tries>0) score+=cfg.temp*noise(rng);
                    if(score>high) {high=score;pos=i;}
                    options.push_back(std::move(b));
                }
                if(teach){
                    double u=uniform(rng);
                    if(u<.20) pos=int(rng()%n);
                    else if(u<.5) pos=int(min_element(costs.begin(),costs.end())-costs.begin());
                    example(q,x,costs,pos);
                }
                note(q,ids[pos]);
                q=std::move(options[pos]);
            }
            record(q.s);
        }
        if(cfg.policy=="adapt") adapt();
        for(auto p:lineage) p->observe(q.s.cost());
        ++w.meter.completions;
        ++tries;
    }
    void beam(const Node& root) {
        path.clear();
        tail(root,"greedy",true);
        path.clear();
        struct Item {Node node; vector<array<int,8>> history; double key;};
        vector<Item> layer{{root,{},0.}};
        while(!layer.empty()){
            vector<Item> next;
            for(auto& item:layer) {
                const auto& q=item.node;
                if(q.f.moves.empty()){++w.meter.completions;continue;}
                for(auto i:shortlist(q,cfg.width)) {
                    path=item.history;
                    note(q,i);
                    auto t=expand(q,i);
                    record(t.s);
                    double key=-t.s.cost();
                    if(!t.f.moves.empty()) key+=t.f.moves[0].gain();
                    next.push_back({std::move(t),path,key});
                }
            }
            stable_sort(next.begin(),next.end(),[](auto& a,auto& b){return a.key>b.key;});
            layer.clear();
            for(auto& candidate:next) {
                layer.push_back(std::move(candidate));
                if(int(layer.size())==cfg.beam) break;
            }
        }
        ++tries;
    }
    void solve(const Problem& p) {
        Node root{p,inspect(p,w.meter,cfg.side)};
        Fork tree;
        try {
            if(cfg.policy=="beam") beam(root);
            else do {
                int64_t before=w.meter.states;
                attempt(root,tree);
                if(w.meter.states==before) break;
            } while(tries<cfg.attempts && w.meter.states<cap);
        } catch(Stop&){}
        if(p.cost()-best.cost()>root.f.cap) throw logic_error("component bound violated");
        auto search_us=elapsed();
        auto prog=compile(best);
        auto us=elapsed();
        if(cfg.labels) {
            cerr<<p.name<<' '<<w.meter.states<<' '<<w.meter.pairs<<' '<<w.meter.completions
                <<' '<<w.visits<<' '<<w.enrich<<' '<<w.meter.predictions<<' '<<us<<'\n';
            return;
        }
        cout<<"{\"task\":\""<<p.name<<"\",\"inputs\":"<<p.inputs<<",\"ops\":[";
        bool first=true;
        for(auto o:prog.ops) {
            cout<<(first?"[":",[")<<o.a<<','<<o.b<<','<<o.d<<']';first=false;
        }
        cout<<"],\"out\":[";
        first=true;
        for(auto t:prog.terms) {
            cout<<(first?"[":",[")<<t.id<<','<<t.p<<']';first=false;
        }
        cout<<"],\"trace\":[";
        first=true;
        for(auto& a:best_path) {
            cout<<(first?"[":",[");first=false;
            for(int j=0;j<8;j++) cout<<(j?",":"")<<a[j];
            cout<<']';
        }
        cout<<"],\"curve\":[";
        first=true;
        for(auto [step,val]:curve){cout<<(first?"[":",[")<<step<<','<<val<<']';first=false;}
        if(cfg.timeline){
            cout<<"],\"times\":[";
            for(size_t i=0;i<times.size();i++) cout<<(i?",":"")<<times[i];
            cout<<"],\"search_us\":"<<search_us<<",\"history\":[";
            for(size_t j=0;j<history.size();j++){
                size_t shared=0;
                if(j) while(shared<min(history[j-1].size(),history[j].size())&&
                      history[j-1][shared]==history[j][shared]) ++shared;
                cout<<(j?",[":"[")<<shared;
                for(size_t i=shared;i<history[j].size();i++) {
                    cout<<",[";
                    for(int k=0;k<8;k++) cout<<(k?",":"")<<history[j][i][k];
                    cout<<']';
                }
                cout<<']';
            }
        }
        cout<<"],\"states\":"<<w.meter.states<<",\"pairs\":"<<w.meter.pairs
            <<",\"visits\":"<<w.visits<<",\"profile\":"<<w.enrich
            <<",\"predictions\":"<<w.meter.predictions<<",\"completions\":"<<w.meter.completions
            <<",\"cap\":"<<root.f.cap<<",\"components\":"<<root.f.parts
            <<",\"active\":"<<root.f.active<<",\"cpu_us\":"<<us<<"}\n";
    }
};
int discover(int argc,char** argv){
    Config c;
    string file;
    for(int i=1;i<argc;i++) {
        string key=argv[i];
        if(key=="--timeline"){c.timeline=true;continue;}
        if(key=="--labels") {c.labels=true;continue;}
        if(key=="--audit") {c.audit=true;continue;}
        if(key=="--rebuild") {c.rebuild=true;continue;}
        if(++i>=argc) throw runtime_error("missing argument");
        string val=argv[i];
        if(key=="--policy") c.policy=val;
        else if(key=="--teacher") c.teacher=val;
        else if(key=="--width") c.width=stoi(val);
        else if(key=="--attempts") c.attempts=stoi(val);
        else if(key=="--budget") c.budget=stoi(val);
        else if(key=="--beam") c.beam=stoi(val);
        else if(key=="--temp") c.temp=stod(val);
        else if(key=="--sample") c.sample=stod(val);
        else if(key=="--seed") c.seed=uint32_t(stoul(val));
        else if(key=="--weights") file=val;
        else if(key=="--side") {
            if(val=="forward") c.side=FORWARD;
            else if(val=="reverse") c.side=BACKWARD;
            else if(val!="both") throw runtime_error("bad direction");
        } else throw runtime_error("unknown flag "+key);
    }
    if(c.policy=="roll"&&c.teacher!="greedy") throw runtime_error("roll uses greedy continuations");
    set<string> policies{"adapt","graph","conflict","local","scarce","net","greedy","look","cap","mass","raw","uct","beam","roll","random"};
    if(!policies.count(c.policy)||c.width<1||c.width>((c.policy=="graph"||c.policy=="local"||c.policy=="greedy"||c.policy=="conflict")?4096:128)||c.attempts<1||c.attempts>100000||
       c.budget<0||c.budget>10000||c.beam<1||c.beam>256||!(c.temp>=0&&c.temp<1e4)||
       !(c.sample>=0&&c.sample<=1)) throw runtime_error("invalid policy or search limits");
    if(c.policy=="net"||c.teacher=="net"||c.policy=="local"||c.teacher=="local") c.model.load(file);
    if(c.policy=="graph"||c.teacher=="graph") c.graph.load(file);
    Problem p;
    while(read_matrix(cin,p)) Engine(p,c).solve(p);
    return 0;
}
} // namespace af
int main(int argc,char** argv){
    try {return af::discover(argc,argv);}
    catch(std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
