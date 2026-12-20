// Preplanned triangle-neighborhood sums. Exact dyadic inputs, one CPU thread.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <ctime>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace {
using namespace std;
using Steady=chrono::steady_clock;
using Field=vector<float>;
using Triple=array<int,3>;
struct Node {
    int index, degree;
    Triple row;
};
struct Pair {
    int a, b, n, m;
    int p[2], q[2];
};
struct Plan {
    string name;
    vector<Pair> pairs;
    vector<Node> singles;
};
volatile float barrier;
int64_t ticks() {
    timespec t{};
    if (clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)!=0) throw runtime_error("CPU clock");
    return int64_t(t.tv_sec)*1000000000LL+t.tv_nsec;
}
void require(bool good) {
    if(!good) throw runtime_error("inconsistent mesh");
}

template<int W, int D>
inline void single(const Node &r, const float *__restrict x, float *__restrict y){
    const float *base=&x[W*r.index];
    const float *a=&x[W*r.row[0]];
    const float *b=&x[W*r.row[1]];
    const float *c=&x[W*r.row[2]];
    float *target=&y[W*r.index];
    for(int j=0;j<W;++j){
        float value=base[j];
        if constexpr(D>=1) value+=a[j];
        if constexpr(D>=2) value+=b[j];
        if constexpr(D>=3) value+=c[j];
        target[j]=value;
    }
}

template<int W, int A, int B>
inline void paired(const Pair &r,const float *__restrict x,float *__restrict y){
    const float *a=&x[r.a*W],*b=&x[r.b*W];
    const float *p=&x[r.p[0]*W],*q=&x[r.p[1]*W];
    const float *s=&x[r.q[0]*W],*t=&x[r.q[1]*W];
    float *u=&y[r.a*W],*v=&y[r.b*W];
    for(int j=0;j<W;++j){
        float z=a[j]+b[j],left=z,right=z;
        if constexpr(A>=1) left+=p[j];
        if constexpr(A>=2) left+=q[j];
        if constexpr(B>=1) right+=s[j];
        if constexpr(B>=2) right+=t[j];
        u[j]=left; v[j]=right;
    }
}

template<int W>
__attribute__((noinline)) void execute(const Plan &s,const float *__restrict x,float *__restrict y){
    for(const Pair &r:s.pairs){
        switch(3*r.n+r.m){
#define HANDLE(A,B) case (3*A+B): paired<W,A,B>(r,x,y);break
            HANDLE(0,0);HANDLE(0,1);HANDLE(0,2);
            HANDLE(1,0);HANDLE(1,1);HANDLE(1,2);
            HANDLE(2,0);HANDLE(2,1);HANDLE(2,2);
#undef HANDLE
            default:throw runtime_error("degree");
        }
    }
    for(const Node &r:s.singles){
        switch(r.degree){
            case 0:single<W,0>(r,x,y);break;
            case 1:single<W,1>(r,x,y);break;
            case 2:single<W,2>(r,x,y);break;
            case 3:single<W,3>(r,x,y);break;
            default:throw runtime_error("degree");
        }
    }
}

template<int W>
void measure(const string &tag,const vector<Node> &rows,const vector<Plan> &plans,
             const vector<int> &permutation){
    int count=int(rows.size())*W;
    int repeats=clamp((240000+count-1)/count,3,4096);
    vector<Field> x(3,Field(count)),out=x,reference=x;
    mt19937 rng(19284+W);
    for(int t=0;t<3;++t){
        if(permutation.empty()){
            for(float &v:x[t]) v=float(int(rng()%1024)-512)/512.f;
        }else{
            for(int u:permutation) for(int j=0;j<W;++j)
                x[t][u*W+j]=float(int(rng()%1024)-512)/512.f;
        }
        for(auto &r:rows){
            for(int j=0;j<W;++j){
                double sum=x[t][r.index*W+j];
                for(int k=0;k<r.degree;++k) sum+=x[t][r.row[k]*W+j];
                reference[t][r.index*W+j]=float(sum);
            }
        }
    }
    // Validate each plan on all fields before timing. Each round includes
    // at least three calls, and every distinct output is checked afterwards.
    for(auto &plan:plans){
        for(int t=0;t<3;t++){
            fill(out[t].begin(),out[t].end(),-999.f);
            execute<W>(plan,x[t].data(),out[t].data());
            require(out[t]==reference[t]);
        }
    }
    vector<int> order;
    for(int k=0;k<int(plans.size());++k) order.push_back(k);
    for(int round=0;round<11;++round){
        shuffle(order.begin(),order.end(),rng);
        for(int k:order){
            const Plan &s=plans[k];
            for(auto &a:out) fill(a.begin(),a.end(),-999.f);
            auto start=Steady::now();
            auto before=ticks();
            for(int j=0;j<repeats;++j){
                int t=(round+j)%3;
                execute<W>(s,x[t].data(),out[t].data());
                barrier=out[t][j%count];
            }
            auto cpu=ticks()-before;
            auto wall=chrono::duration_cast<chrono::nanoseconds>(Steady::now()-start).count();
            require(out==reference);
            size_t bytes=s.pairs.size()*sizeof(Pair)+s.singles.size()*sizeof(Node);
            cout<<tag<<','<<s.name<<','<<W<<','<<round<<','<<rows.size()<<','<<s.pairs.size()
                <<','<<bytes<<','<<repeats<<','<<cpu<<','<<wall<<'\n';
        }
    }
    cout.flush();
}

void panel(const string &tag,int n,bool permuted){
    require(n>0 && n<=100000);
    vector<int> permutation;
    if(permuted){
        vector<bool> seen(n);
        permutation.resize(n);
        for(int &u:permutation){
            require(bool(cin>>u)&&u>=0&&u<n&&!seen[u]);
            seen[u]=true;
        }
    }
    vector<Node> rows(n);
    for(int j=0;j<n;++j){
        auto &r=rows[j];
        r.index=j;
        require(bool(cin>>r.degree)&&0<=r.degree&&r.degree<=3);
        for(int k=0;k<r.degree;k++)
            require(bool(cin>>r.row[k])&&r.row[k]>=0&&r.row[k]<n&&r.row[k]!=j);
    }
    vector<Plan> plans{{"direct",{},rows}};
    for(int i=0;i<4;++i){
        Plan p,ordered;
        int k;
        require(bool(cin>>p.name>>k)&&k>=0&&k<=n/2);
        vector<bool> used(n);
        for(int t=0;t<k;++t){
            Pair r{};
            require(bool(cin>>r.a>>r.b)&&r.a>=0&&r.a<n&&r.b>=0&&r.b<n&&
                    r.a!=r.b&&!used[r.a]&&!used[r.b]);
            used[r.a]=used[r.b]=true;
            for(int j=0;j<rows[r.a].degree;++j)
                if(rows[r.a].row[j]!=r.b){
                    require(r.n<2);
                    r.p[r.n++]=rows[r.a].row[j];
                }
            for(int j=0;j<rows[r.b].degree;++j)
                if(rows[r.b].row[j]!=r.a){
                    require(r.m<2);
                    r.q[r.m++]=rows[r.b].row[j];
                }
            require(r.n+1==rows[r.a].degree&&r.m+1==rows[r.b].degree);
            p.pairs.push_back(r);
            ordered.singles.push_back(rows[r.a]);ordered.singles.push_back(rows[r.b]);
        }
        for(int j=0;j<n;++j)if(!used[j]){
            p.singles.push_back(rows[j]);ordered.singles.push_back(rows[j]);
        }
        if(i==0){
            require(p.name=="compiled");
            ordered.name="direct-order";
            plans.push_back(std::move(ordered));
        }
        plans.push_back(std::move(p));
    }
    measure<1>(tag,rows,plans,permutation);
    measure<16>(tag,rows,plans,permutation);
    measure<64>(tag,rows,plans,permutation);
    measure<256>(tag,rows,plans,permutation);
}
}
int main(int argc,char **argv){
    bool permuted=argc==2&&std::string(argv[1])=="--permuted";
    require(argc==1||permuted);
    std::ios::sync_with_stdio(false);
    std::cout<<"panel,plan,width,round,cells,pairs,plan_bytes,repeats,cpu_ns,elapsed_ns\n";
    std::string name;
    int n;
    while(std::cin>>name>>n) panel(name,n,permuted);
}
