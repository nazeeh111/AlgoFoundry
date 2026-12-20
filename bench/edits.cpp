// Compare independent query algorithms. Every change set starts at the same tree.
#include "../kernels/dispatch.hpp"
#include <memory>
#include <chrono>
#include <ctime>
#include <iostream>
#include <numeric>
#include <queue>
#include <random>
#include <string>

namespace {
using namespace af;
using Wall=std::chrono::steady_clock;
using I64=std::int64_t;
using std::string;

I64 clock_ns() {
    timespec t{};
    if(clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)!=0) throw std::runtime_error("process clock");
    return I64(t.tv_sec)*1000000000LL+t.tv_nsec;
}
I64 difference(Wall::time_point start) {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(Wall::now()-start).count();
}

// Independent, order-free checker. Strip a leaf and its neighbor, deleting
// incident edges. Rebuild the degree sums after each set of restrictions.
class Leaf {
    vector<Ints> neighbors;
    Ints deg,sum,d0,s0,queue;
    const Ints &p;
public:
    explicit Leaf(const Ints &tree):neighbors(tree.size()),d0(tree.size()),s0(tree.size()),p(tree) {
        for(int u=0;u<int(p.size());++u) if(p[u]>=0) {
            int v=p[u];
            neighbors[u].push_back(v);neighbors[v].push_back(u);
            ++d0[u];++d0[v];s0[u]^=v;s0[v]^=u;
        }
    }
    int query(const Ints &cuts) {
        deg=d0;sum=s0;queue.clear();
        for(int u:cuts) {int v=p[u];--deg[u];--deg[v];sum[u]^=v;sum[v]^=u;}
        for(int u=0;u<int(p.size());++u) if(deg[u]==1) queue.push_back(u);
        int taken=0;
        while(!queue.empty()) {
            int u=queue.back();
            queue.pop_back();
            if(deg[u]!=1) continue;
            int v=sum[u];
            require(deg[v]>0,"leaf points to deleted vertex");
            ++taken;
            deg[u]=deg[v]=0;
            for(int other:neighbors[v]) if(deg[other]) {
                int child=p[v]==other?v:other;
                // In the dense timing workload mark cuts using an array.
                if(off[child]) continue;
                sum[other]^=v;
                if(--deg[other]==1) queue.push_back(other);
            }
        }
        return taken;
    }
    vector<Byte> off;
    int solve(const Ints &cuts) {
        off.assign(p.size(),0);
        for(int u:cuts){require(u>0 && u<int(p.size()) && !off[u],"cut list");off[u]=1;}
        return query(cuts);
    }
};

// Classical comparator. Greedily match each unmatched vertex to its parent
// after all descendants have been processed. No learned code is needed.
class Scan {
    Ints p;
    vector<Byte> used,blocked;
public:
    explicit Scan(const Ints &tree):p(tree),used(p.size()),blocked(p.size()) {}
    int query(const Ints &cuts) {
        for(int u:cuts) blocked[u]=1;
        std::fill(used.begin(),used.end(),0);
        int k=0;
        for(int u=int(p.size())-1;u>0;--u)
            if(!blocked[u] && !used[u] && !used[p[u]]) {
                used[p[u]]=1;
                ++k;
            }
        for(int u:cuts) blocked[u]=0;
        return k;
    }
    std::size_t payload() const {return p.size()*sizeof(int)+used.size()+blocked.size();}
};

// A strong practical baseline. Dirty parents are revisited at most once.
// IDs give a reverse topological order. Stop when the state is unchanged.
class Incremental {
    Ints p,num,delta,heap,touched;
    vector<Byte> queued,blocked;
    int base=0;
    void add(int u,int diff) {
        if(!diff) return;
        delta[u]+=diff;
        if(!queued[u]) {
            queued[u]=1;
            heap.push_back(u);
            std::push_heap(heap.begin(),heap.end());
            touched.push_back(u);
        }
    }
public:
    explicit Incremental(const Ints &tree):p(tree),num(p.size()),delta(p.size()),queued(p.size()),blocked(p.size()) {
        for(int u=int(p.size())-1;u>=0;--u) {
            if(num[u]) ++base;
            else if(p[u]>=0) ++num[p[u]];
        }
    }
    int query(const Ints &cuts) {
        int total=base;
        for(int v:cuts) {
            blocked[v]=1;
            if(!num[v]) add(p[v],-1);
        }
        while(!heap.empty()) {
            std::pop_heap(heap.begin(),heap.end());
            int u=heap.back();
            heap.pop_back();
            int diff=int(num[u]+delta[u]==0)-int(num[u]==0);
            total-=diff;
            if(u && !blocked[u]) add(p[u],diff);
        }
        for(int u:touched){queued[u]=0;delta[u]=0;}
        touched.clear();
        for(int u:cuts) blocked[u]=0;
        return total;
    }
    std::size_t payload() const {return 3*p.size()*sizeof(int)+queued.size()+blocked.size();}
};

struct Timing {
    I64 cpu,wall;
};
struct Stopwatch {
    Wall::time_point wall=Wall::now();
    I64 cpu=clock_ns();
    Timing stop() const {return {clock_ns()-cpu,difference(wall)};}
};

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
