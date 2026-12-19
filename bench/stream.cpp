// Compare both variants in one shuffled run with changing input fields.
#define AF_STREAM 1
#include "kernel.cpp"

__attribute__((noinline)) void fused(const Plan& plan,int n,vector<Top>& fields,vector<Top>& out){
    for(auto [a,b]:plan.shared){
        fields[n]=combine(fields[a],fields[b]);++n;
    }
    const Top zero{};
    for(size_t j=0;j<plan.rows.size();j++){
        const auto& row=plan.rows[j];
        const auto& u=row.from;
        const auto& a=fields[u[0]];
        switch(row.n){
            case 1: out[j]=a;break;
            case 2: out[j]=combine(a,fields[u[1]]);break;
            case 3: out[j]=tournament(a,fields[u[1]],fields[u[2]],zero);break;
            case 4: out[j]=tournament(a,fields[u[1]],fields[u[2]],fields[u[3]]);break;
            default: throw runtime_error("invalid arity");
        }
    }
}

void compare(string name,int n,int m,int edges,const vector<Plan>& plans){
    mt19937 gen(70802);
    // The total working storage across the stream stays bounded.
    int count=max(4,min(96,150000/edges));
    vector<vector<Top>> src(count,vector<Top>(n+edges)),outputs(count,vector<Top>(m));
    vector<vector<Top>> expected(count,vector<Top>(m));
    vector<int> jobs(plans.size()*2);iota(jobs.begin(),jobs.end(),0);
    for(int trial=0;trial<=11;trial++){
        for(int k=0;k<count;k++){
            for(int t=0;t<n;t++){
                for(auto& v:src[k][t])v=(k==0&&trial==0)?gen()%3:gen()%1000000;
                sort(src[k][t].rbegin(),src[k][t].rend());
            }
            for(int i=0;i<m;i++)expected[k][i]=brute(src[k],plans[0].rows[i]);
        }
        shuffle(jobs.begin(),jobs.end(),gen);
        for(int id:jobs){
            const auto& p=plans[id/2];
            auto begin=chrono::steady_clock::now();
            auto cpu=clock();
            for(int k=0;k<count;k++){
                if(id%2) fused(p,n,src[k],outputs[k]);
                else kernel(p,n,src[k],outputs[k]);
            }
            auto elapsed=clock()-cpu;
            auto end=chrono::steady_clock::now();
            if(outputs!=expected)throw runtime_error("incorrect merged output");
            if(trial){
                auto wall=chrono::duration_cast<chrono::nanoseconds>(end-begin).count();
                cout<<name<<','<<(id%2?"tournament":"binary")<<','<<p.name<<','<<n<<','<<m<<','<<edges<<','
                    <<edges-m-p.shared.size()<<','<<sizeof(Top)*p.shared.size()<<','
                    <<trial<<','<<count<<','<<llround(double(elapsed)*1e9/CLOCKS_PER_SEC)
                    <<','<<wall<<'\n';
            }
        }
    }
}
int main(){
    ios::sync_with_stdio(false);
    cout<<"region,kernel,plan,inputs,outputs,edges,combines,scratch_bytes,trial,repeats,cpu_ns,wall_ns\n";
    string region;
    int n,m,edges,count;
    while(cin>>region>>n>>m>>edges>>count){
        if(n<1||m<1||edges<m||edges<n||edges>50000||count!=5) return 2;
        vector<Plan> plans(count);
        for(auto& plan:plans){
            int k;
            if(!(cin>>plan.name>>k)||k<0||k>edges) return 2;
            for(int i=0;i<k;i++){
                int a,b;
                if(!(cin>>a>>b)||a<0||a>=n||b<0||b>=n)return 2;
                plan.shared.emplace_back(a,b);
            }
            for(int i=0;i<m;i++){
                Row r{};
                if(!(cin>>r.n)||r.n<1||r.n>4)return 2;
                for(int j=0;j<r.n;j++)if(!(cin>>r.from[j])||r.from[j]<0||r.from[j]>=n+k)return 2;
                plan.rows.push_back(r);
            }
        }
        if(plans[0].name!="direct"||!plans[0].shared.empty())return 2;
        compare(region,n,m,edges,plans);
    }
}
