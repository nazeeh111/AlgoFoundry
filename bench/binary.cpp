// Share the same scan, leaf and propagation controls as the original benchmark.
#include "controls.hpp"
#include "../kernels/binary.hpp"
#include <memory>

namespace {
const string label[]={"specialized","generic","ordered","incremental","unary"};
struct Panel {
    std::unique_ptr<Index> specialized;
    std::unique_ptr<BinaryIndex<Machine>> all;
    std::unique_ptr<Incremental> incremental;
    std::unique_ptr<Propagation<true>> unary;
    std::array<Timing,5> times{};
    Panel(const Ints &p,const Program &model) {
        Stopwatch w;
        specialized=std::make_unique<Index>(p,model);
        times[0]=w.stop();w=Stopwatch{};
        all=std::make_unique<BinaryIndex<Machine>>(p,Machine(model));
        times[1]=w.stop();times[2]=times[1];w=Stopwatch{};
        incremental=std::make_unique<Incremental>(p);
        times[3]=w.stop();w=Stopwatch{};
        unary=std::make_unique<Propagation<true>>(p);
        times[4]=w.stop();
    }
    std::size_t payload(int k) const {
        if(k==0) return specialized->payload();
        if(k==3) return incremental->payload();
        if(k==4) return unary->payload();
        return all->payload()+sizeof(Machine);
    }
    __attribute__((noinline)) Sum get(int k,const Ints &raw,const Ints &ordered) {
        if(k==0) return specialized->query(raw);
        if(k==1) return all->query(raw);
        if(k==2) return all->ordered(ordered);
        if(k==3) return incremental->query(raw);
        return unary->query(raw).savings;
    }
};
void bench(const string &name,const Ints &p,const Program &model,std::mt19937 &random) {
    int n=int(p.size());
    Panel a(p,model);
    Leaf ref(p);
    for(int j=0;j<9;++j) {
        Panel b(p,model);
        require(b.all->base()==b.specialized->base(),"initial prediction");
        for(int k=0;k<5;++k) {
            if(k==2) continue; // Both interfaces refer to the exact same index.
            std::cout<<name<<",build,"<<label[k]<<','<<n<<",0,"<<j<<",1,1,"<<b.times[k].cpu
                     <<','<<b.times[k].wall<<','<<b.payload(k)<<'\n';
        }
    }
    int num;
    require(bool(std::cin>>num)&&num==4,"batch groups");
    while(num--) {
        int count,k;
        require(bool(std::cin>>k>>count)&&count==64&&k>0&&k<n,"group size");
        vector<Ints> raw(count,Ints(k)),sorted;
        Ints answers;
        for(auto &q:raw) {
            for(int &x:q) require(bool(std::cin>>x)&&x>0&&x<n,"invalid edge");
            answers.push_back(ref.solve(q));
            sorted.push_back(q);a.all->order(sorted.back());
        }
        std::cout<<name<<",answers,leaf,"<<n<<','<<k<<",0,"<<count<<",1,0,0,";
        for(int i=0;i<count;++i) std::cout<<(i?" ":"")<<answers[i];
        std::cout<<"\n";
        Ints order{0,1,2,3,4},repeats(5);
        for(int h:order) {
            Stopwatch t;
            for(int r=0;r<2;++r) for(int i=0;i<count;++i)
                require(a.get(h,raw[i],sorted[i])==answers[i],"warm-up");
            repeats[h]=std::clamp(int(600000/std::max<I64>(1,t.stop().cpu)),1,1024);
        }
        vector<Sum> results(count * (*std::max_element(repeats.begin(),repeats.end())));
        for(int round=0;round<11;++round) {
            std::shuffle(order.begin(),order.end(),random);
            for(int h:order) {
                std::fill(results.begin(),results.begin()+count*repeats[h],-1);
                Stopwatch t;
                for(int r=0;r<repeats[h];++r) for(int i=0;i<count;++i)
                    results[r*count+i]=a.get(h,raw[i],sorted[i]);
                auto block=t.stop();
                for(int i=0;i<count*repeats[h];++i)
                    require(results[i]==answers[i%count],"timed answer");
                std::cout<<name<<",query,"<<label[h]<<','<<n<<','<<k<<','<<round<<','<<count<<','
                         <<repeats[h]<<','<<block.cpu<<','<<block.wall<<','<<a.payload(h)<<"\n";
            }
        }
    }
    std::cout.flush();
}
}
int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    Program model;
    for(int &v:model.op) require(bool(std::cin>>v),"binary table");
    for(int &v:model.unary) require(bool(std::cin>>v),"unary table");
    for(int &v:model.cost) require(bool(std::cin>>v),"charges");
    std::cout<<"tag,stage,method,n,k,round,cases,repeats,cpu_ns,elapsed_ns,payload\n";
    int n;
    std::mt19937 rng(31319655);
    string name;
    while(std::cin>>name>>n) {
        require(n>0 && n<=1000000,"size");
        Ints p(n);
        for(int &v:p) require(bool(std::cin>>v),"parent");
        validate(p);
        require(p[0]==-1 && std::count(p.begin(),p.end(),-1)==1,"need one tree");
        bench(name,p,model,rng);
    }
    require(std::cin.eof(),"bad source input");
}
