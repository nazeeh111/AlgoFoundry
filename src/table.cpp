// Exhaust every ordered neighborhood of the two-round grid policy.
// Reject export if a rounded score depends on summation order.
#include "graph.hpp"
namespace af {
Emb vertex(const Round& t, Emb x,const Emb* other){
    if(other) GraphPolicy::add(x,*other);
    Emb y=t.v_bias;
    GraphPolicy::project(y,x,t.vertex,other?.5:1.);
    GraphPolicy::activate(y,t.v_scale,other?1.:0.);
    return y;
}
Emb face(const Round& t, const Emb& start,const array<Emb,4>& bonds){
    Emb mean{},a=t.a_bias;
    for(const auto& v:bonds) GraphPolicy::add(mean,v);
    GraphPolicy::project(a,start,t.skip);
    GraphPolicy::project(a,mean,t.action,.25);
    GraphPolicy::activate(a,t.a_scale,0.);
    return a;
}
int compile_table(const GraphPolicy& net){
    Emb z=net.bias;
    GraphPolicy::activate(z,net.scale,0.);
    Emb private_bond=vertex(net.layers[0],z,nullptr);
    Emb shared_bond=vertex(net.layers[0],z,&z);
    array<Emb,16> first;
    array<array<Emb,16>,16> next;
    for(int m=0;m<16;m++) {
        array<Emb,4> bonds;
        for(int i=0;i<4;i++) bonds[i]=(m>>i&1)?shared_bond:private_bond;
        first[m]=face(net.layers[0],z,bonds);
    }
    for(int m=0;m<16;m++) for(int j=0;j<16;j++)
        next[m][j]=vertex(net.layers[1],first[m],j?&first[j]:nullptr);
    map<vector<int>,long long> table;
    for(int code=0;code<65536;code++){
        int m=0;
        vector<int> sig;
        for(int i=0;i<4;i++) {
            int v=(code>>(4*i))&15;
            if(v){
                m|=1<<i;
                int d=0;
                for(int t=v;t;t>>=1) d+=t&1;
                sig.push_back(d);
            }
        }
        sort(sig.begin(),sig.end());
        array<Emb,4> bonds;
        for(int i=0;i<4;i++) bonds[i]=next[m][(code>>(4*i))&15];
        auto a=face(net.layers[1],first[m],bonds);
        double x=0;
        for(int k=0;k<CHANNELS;k++) x+=net.head[k]*a[k];
        long long val=llround(x*1e6);
        auto item=table.emplace(sig,val);
        if(!item.second&&item.first->second!=val) {
            cerr<<"order-sensitive score at configuration "<<code<<": "
                <<item.first->second<<" vs "<<val<<'\n';
            return 2;
        }
    }
    if(table.size()!=70) throw logic_error("missing signature");
    cout<<"[";
    bool done=false;
    for(auto& [s,v]:table) {
        cout<<(done?",[[":"[[");done=true;
        for(size_t i=0;i<s.size();i++) cout<<(i?",":"")<<s[i];
        cout<<"],"<<v<<"]";
    }
    cout<<"]\n";
    return 0;
}
} // namespace af
int main(int argc,char** argv){
    try {
        if(argc!=2) throw std::runtime_error("expected one AF3 path");
        af::GraphPolicy p;
        p.load(argv[1]);
        return af::compile_table(p);
    } catch(std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}
}
