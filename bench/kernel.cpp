// One thread. Identical indirect loops for every schedule. No timing of I/O,
// plan construction, reference calculations or allocation inside the kernel.
#include <cmath>
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <ctime>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;

struct Row { int n; array<int,4> from; };
struct Plan { string name; vector<pair<int,int>> shared; vector<Row> rows; };
using V32=array<uint32_t,32>;
using Top=array<uint32_t,8>;

inline V32 combine(const V32& a,const V32& b) {
    V32 z;
    for(int j=0;j<32;j++) z[j]=a[j]+b[j];
    return z;
}
inline Top combine(const Top& a,const Top& b) {
    Top z;
    int u=0,v=0;
    for(int i=0;i<8;i++) {
        bool take=a[u]>=b[v];
        z[i]=take?a[u]:b[v];
        u+=take;v+=!take;
    }
    return z;
}
#if defined(AF_EXTENDED) || defined(AF_STREAM)
// Two two-way streams. Only refresh the pair that supplied the last item.
// A missing fourth list supplies zero, the minimum possible unsigned item.
inline Top tournament(const Top& a,const Top& b,const Top& c,const Top& d){
    Top out;
    int x=0,y=0,u=0,v=0;
    bool p=a[0]>=b[0],q=c[0]>=d[0];
    uint32_t left=p?a[0]:b[0],right=q?c[0]:d[0];
    for(int i=0;i<7;++i){
        if(left>=right){
            out[i]=left;
            x+=p;y+=!p;
            p=a[x]>=b[y];
            left=p?a[x]:b[y];
        } else {
            out[i]=right;
            u+=q;v+=!q;
            q=c[u]>=d[v];
            right=q?c[u]:d[v];
        }
    }
    out[7]=max(left,right);
    return out;
}
#endif
template<typename T>
__attribute__((noinline)) void kernel(const Plan& plan,int n,vector<T>& fields,vector<T>& out){
    for(auto [a,b]:plan.shared){
        fields[n]=combine(fields[a],fields[b]);++n;
    }
    for(size_t j=0;j<plan.rows.size();j++){
        const auto& row=plan.rows[j];
        const auto& u=row.from;
        const T& a=fields[u[0]];
#ifdef AF_EXTENDED
        if constexpr (tuple_size<T>::value==8) {
            static const Top zero{};
            switch(row.n) {
                case 1: out[j]=a; break;
                case 2: out[j]=combine(a,fields[u[1]]);break;
                case 3: out[j]=tournament(a,fields[u[1]],fields[u[2]],zero);break;
                case 4: out[j]=tournament(a,fields[u[1]],fields[u[2]],fields[u[3]]);break;
                default: throw runtime_error("unexpected arity");
            }
            continue;
        }
#endif
        switch(row.n) {
            case 1: out[j]=a; break;
            case 2: out[j]=combine(a,fields[u[1]]);break;
            case 3: out[j]=combine(combine(a,fields[u[1]]),fields[u[2]]);break;
            case 4: out[j]=combine(combine(a,fields[u[1]]),combine(fields[u[2]],fields[u[3]]));break;
            default: throw runtime_error("unexpected arity");
        }
    }
}
template<typename T> T brute(const vector<T>& f,const Row& r){
    T out{};
    if constexpr (tuple_size<T>::value==8) {
        vector<uint32_t> all;
        for(int i=0;i<r.n;i++){
            auto& field=f[r.from[i]];
            all.insert(all.end(),field.begin(),field.end());
        }
        sort(all.begin(),all.end(),greater<uint32_t>());
        copy_n(all.begin(),8,out.begin());
    } else {
        for(int i=0;i<r.n;i++) for(int j=0;j<32;j++)
            out[j]+=f[r.from[i]][j];
    }
    return out;
}
volatile uint64_t sink=0;
template<typename T> void test(string region,string kind,int n,int m,int edges,
                                const vector<Plan>& plans) {
    mt19937 gen(82509);
    vector<T> fields(n+edges),out(m);
    for(int trial=0;trial<4;trial++) {
        for(int i=0;i<n;i++){
            for(auto& v:fields[i]) v=trial==0?0:trial==1?UINT32_MAX:trial==2?gen()%4:gen()%1000000;
            if constexpr (tuple_size<T>::value==8) sort(fields[i].rbegin(),fields[i].rend());
        }
        vector<T> ref(m);
        for(int i=0;i<m;i++) ref[i]=brute(fields,plans[0].rows[i]);
        for(const auto& plan:plans){
            kernel(plan,n,fields,out);
            if(out!=ref) throw runtime_error("failed direct check");
        }
    }
    vector<int> jobs(plans.size());iota(jobs.begin(),jobs.end(),0);
#ifdef AF_EXTENDED
    int repeats=max(8,640000/edges);
#else
    int repeats=max(4,40000/edges);
#endif
    for(int pass=0;pass<12;pass++) {
        shuffle(jobs.begin(),jobs.end(),gen);
        for(auto j:jobs) {
            auto& plan=plans[j];
            auto start=chrono::steady_clock::now();
            auto cpu=clock();
            for(int r=0;r<repeats;r++) {
                kernel(plan,n,fields,out);
                sink+=out[(r+pass)%m][r%out[0].size()];
            }
            auto elapsed=clock()-cpu;
            auto stop=chrono::steady_clock::now();
            if(pass) {
                auto wall=chrono::duration_cast<chrono::nanoseconds>(stop-start).count();
                cout<<region<<','<<kind<<','<<plan.name<<','<<n<<','<<m<<','<<edges<<','
                    <<edges-m-plan.shared.size()<<','<<sizeof(T)*plan.shared.size()<<','
                    <<pass<<','<<repeats<<','<<llround(double(elapsed)*1e9/CLOCKS_PER_SEC)
                    <<','<<wall<<'\n';
            }
        }
    }
}
#ifndef AF_STREAM
int main(){
    ios::sync_with_stdio(false);
    cout<<"region,kernel,plan,inputs,outputs,edges,combines,scratch_bytes,trial,repeats,cpu_ns,wall_ns\n";
    string region;
    int n,m,edges,count;
    while(cin>>region>>n>>m>>edges>>count) {
        if(n<1||m<1||edges<m||edges>50000||count!=5) return 2;
        vector<Plan> plans(count);
        for(auto& plan:plans) {
            int k;
            if(!(cin>>plan.name>>k)||k<0||k>edges) return 2;
            for(int i=0;i<k;i++) {
                int a,b;
                if(!(cin>>a>>b)||a<0||a>=n||b<0||b>=n) return 2;
                plan.shared.emplace_back(a,b);
            }
            for(int i=0;i<m;i++){
                Row r{};
                if(!(cin>>r.n)||r.n<1||r.n>4) return 2;
                for(int j=0;j<r.n;j++) if(!(cin>>r.from[j])||r.from[j]<0||r.from[j]>=n+k) return 2;
                plan.rows.push_back(r);
            }
        }
        if(!plans[0].shared.empty()) return 2;
        test<V32>(region,"sum32",n,m,edges,plans);
#ifdef AF_EXTENDED
        test<Top>(region,"tournament",n,m,edges,plans);
#else
        test<Top>(region,"top8",n,m,edges,plans);
#endif
    }
    return 0;
}
#endif
