#include "controls.hpp"
#include <memory>

namespace {
// A distinct entry point prevents the optimizer from assuming that repeated
// queries can be hoisted out of the repetition loop.
class Methods {
    Scan scan;
    Incremental direct;
    Index index;
    Ints lookup;
    std::unique_ptr<Propagation<true>> unary;
    std::unique_ptr<Dispatcher> hybrid;
public:
    Methods(const Ints &p,const Program &model,Stopwatch &watch,vector<Timing> &build,bool extended=false):
        scan(p),direct((build.push_back(watch.stop()),watch=Stopwatch{},p)),
        index((build.push_back(watch.stop()),watch=Stopwatch{},p),model) {
        build.push_back(watch.stop());
        watch=Stopwatch{};
        lookup.resize(p.size());
        for(int i=1;i<int(p.size());++i) lookup[i]=index.single(i);
        build.push_back(watch.stop());
        if(extended) {
            watch=Stopwatch{};
            unary=std::make_unique<Propagation<true>>(p);
            build.push_back(watch.stop());
            watch=Stopwatch{};
            hybrid=std::make_unique<Dispatcher>(p,model);
            build.push_back(watch.stop());
        }
    }
    Answer route(const Ints &cuts) {return hybrid->query(cuts);}
    std::size_t size(int k) const {
        if(k==0) return scan.payload();
        if(k==1) return direct.payload();
        if(k==2) return index.payload();
        if(k==4) return unary->payload();
        if(k==5) return hybrid->payload();
        return lookup.size()*sizeof(int);
    }
    __attribute__((noinline)) int query(int k,const Ints &cuts) {
        if(k==0) return scan.query(cuts);
        if(k==1) return direct.query(cuts);
        if(k==2) return index.query(cuts);
        if(k==4) return unary->query(cuts).savings;
        if(k==5) return hybrid->query(cuts).savings;
        require(cuts.size()==1,"lookup is single-edit only");
        return lookup[cuts[0]];
    }
};

const string names[]={"scan","incremental","index","lookup","unary","hybrid"};
void validate_all(Methods &a,const Ints &cuts,int expected) {
    for(int k=0;k<(cuts.size()==1?4:3);++k)
        require(a.query(k,cuts)==expected,"disagreement with leaf checker");
}

void mesh(const string &tag,const Ints &p,const Program &model) {
    vector<Timing> build;
    Stopwatch w;
    Methods methods(p,model,w,build);
    Leaf reference(p);
    int start=reference.solve({});
    validate_all(methods,{},start);
    string results;
    int n=int(p.size());
    for(int k:{1,2}) {
        for(int i=1;i<n;++i) for(int j=(k==1?0:i+1);j<(k==1?1:n);++j) {
            Ints changes{i};
            if(k==2) changes.push_back(j);
            int answer=reference.solve(changes);
            validate_all(methods,changes,answer);
            require(start>=answer && start-answer<=k,"sensitivity bound");
            results.push_back(char('0'+start-answer));
        }
    }
    std::cout<<tag<<' '<<start<<' '<<results<<'\n';
}

void speed(const string &tag,const Ints &p,const Program &model,std::mt19937 &rng,bool extended) {
    // Separate timed construction, median of nine repeats after one warm-up.
    vector<Timing> warm;
    Stopwatch w;
    Methods a(p,model,w,warm,extended);
    Leaf reference(p);
    validate_all(a,{},reference.solve({}));
    int n=int(p.size());
    for(int i=0;i<9;++i) {
        vector<Timing> times;
        times.reserve(6);
        Stopwatch sw;
        Methods b(p,model,sw,times,extended);
        for(int k=0;k<int(times.size());++k)
            std::cout<<tag<<",build,"<<names[k]<<','<<n<<",0,"<<i<<",1,1,"<<times[k].cpu
                     <<','<<times[k].wall<<','<<b.size(k)<<"\n";
        require(b.query(2,{1})==b.query(3,{1}),"invalid lookup");
    }
    int groups;
    require(bool(std::cin>>groups)&&groups==5,"groups");
    while(groups--) {
        int edits,count;
        require(bool(std::cin>>edits>>count)&&edits>0&&edits<n&&count>0&&count<1024,"batch");
        vector<Ints> changes(count,Ints(edits));
        Ints correct;
        for(auto &row:changes) {
            for(int &v:row) require(bool(std::cin>>v)&&v>0&&v<n,"bad ID");
            int answer=reference.solve(row);
            validate_all(a,row,answer);
            correct.push_back(answer);
        }
        std::cout<<tag<<",answers,leaf,"<<n<<','<<edits<<",0,"<<count<<",1,0,0,";
        for(int i=0;i<count;++i) std::cout<<(i?" ":"")<<correct[i];
        std::cout<<"\n";
        Ints order{0,1,2};
        if(edits==1) order.push_back(3);
        if(extended) {
            order.push_back(4);
            order.push_back(5);
            std::cout<<tag<<",routes,hybrid,"<<n<<','<<edits<<",0,"<<count<<",1,0,0,";
            for(int i=0;i<count;++i) {
                Answer ans=a.route(changes[i]);
                require(ans.savings==correct[i] && ans.visits<=4*changes[i].size(),"dispatch bound");
                require(a.query(4,changes[i])==correct[i],"unary propagation");
                std::cout<<(i?" ":"")<<int(ans.route)<<'/'<<ans.visits;
            }
            std::cout<<'\n';
        }
        Ints repeats(6);
        Ints answers(count);
        for(int k:order) {
            Stopwatch start;
            for(int r=0;r<5;++r) for(int i=0;i<count;++i) answers[i]=a.query(k,changes[i]);
            auto dt=start.stop();
            require(answers==correct,"warm-up");
            repeats[k]=std::clamp(int(1000000/std::max<I64>(1,dt.cpu)),1,2048);
        }
        Ints out(count*(*std::max_element(repeats.begin(),repeats.end())));
        for(int round=0;round<11;++round) {
            std::shuffle(order.begin(),order.end(),rng);
            for(int k:order) {
                std::fill(out.begin(),out.begin()+count*repeats[k],-1);
                Stopwatch begin;
                for(int r=0;r<repeats[k];++r) for(int i=0;i<count;++i)
                    out[r*count+i]=a.query(k,changes[i]);
                auto dt=begin.stop();
                for(int i=0;i<count*repeats[k];++i) require(out[i]==correct[i%count],"timed output");
                std::cout<<tag<<",query,"<<names[k]<<','<<n<<','<<edits<<','<<round<<','<<count<<','
                         <<repeats[k]<<','<<dt.cpu<<','<<dt.wall<<','<<a.size(k)<<"\n";
            }
        }
    }
    std::cout.flush();
}
}

int main(int argc,char **argv) {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    require(argc==2,"choose mesh, speed or dispatch");
    const bool extended=string(argv[1])=="dispatch";
    const bool timed=extended||string(argv[1])=="speed";
    require(timed||string(argv[1])=="mesh","unknown mode");
    Program model;
    for(int &x:model.op) require(bool(std::cin>>x),"missing fold");
    for(int &x:model.unary) require(bool(std::cin>>x),"missing unary");
    for(int &x:model.cost) require(bool(std::cin>>x),"missing charge");
    model.absorber();
    if(timed) std::cout<<"tag,stage,method,n,k,round,cases,repeats,cpu_ns,elapsed_ns,payload\n";
    std::mt19937 rng(249201);
    string tag;
    int n;
    while(std::cin>>tag>>n) {
        require(n>0&&n<=1000000,"size");
        Ints parent(n);
        for(int &x:parent) require(bool(std::cin>>x),"parent");
        validate(parent);
        require(parent[0]==-1 && std::count(parent.begin(),parent.end(),-1)==1,"connected tree only");
        if(timed) speed(tag,parent,model,rng,extended); else mesh(tag,parent,model);
    }
    require(std::cin.eof(),"truncated input");
}
