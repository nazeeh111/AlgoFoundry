// Recheck all prices one binary query at a time. This translation unit
// does not include the learner. For each cut group actions by loss.
// Count all compatible pairs through the first two coefficients.
#include <algorithm>
#include <array>
#include <iostream>
#include <map>
#include <set>
#include <cstdint>
#include <stdexcept>
#include <tuple>
#include <vector>
using namespace std;
using I=int64_t;
using Vec=array<I,26>;
using Law=vector<tuple<int,int,I>>;
struct Option { int id; Vec x; };
using Word=vector<pair<int,int>>;
struct Item {
    vector<Option> offered;
    int floor,cut,l,r;
    I winners,seconds;
};
void verify(bool value,const string& msg) {
    if (!value) throw runtime_error(msg);
}

struct Batch {
    string source,key;
    int level=0,n=0,labels=0,A=0,C=0;
    vector<Vec> base;
    vector<int> rank;
    vector<char> truth;
    vector<Word> list;
    vector<vector<int>> groups;
    map<vector<int>,Item> cache;

    void init() {
        cin>>source>>key>>level>>n>>labels>>A>>C;
        verify(cin && 1<=n && n<=16 && labels>=2*n && A>0 && A<=16384 &&
               C>=0 && C<=4*(n-1),"dimensions");
        base.resize(labels);rank.resize(labels);
        for(int u=0;u<labels;++u) {
            cin>>rank[u];
            for(int j=0;j<16;++j) cin>>base[u][j];
        }
        list.resize(A,Word(n));
        for(auto& option:list)for(auto& x:option) {
            cin>>x.first>>x.second;
            verify(0<=x.first && x.first<labels && 0<=x.second && x.second<labels &&
                   x.first!=x.second,"duplicate candidate");
        }
        for(int g=0;g<C;++g) {
            int mask;cin>>mask;
            verify(0<mask && mask<(1<<n)-1,"bad partition");
            groups.emplace_back();
            for(int i=0;i<n;++i)if(mask&(1<<i))groups.back().push_back(i);
        }
        for(int i=0;i<labels;++i) {
            int v;cin>>v;
            verify(cin && (v==0 || v==1),"label");
            truth.push_back(char(v));
        }
    }

    Item compute(const vector<int>& D) const {
        vector<int> failed(labels);
        for(int x:D) failed[x]=1;
        vector<vector<int>> bill(n,vector<int>(A,0));
        vector<int> total(A,0);
        for(int i=0;i<n;++i)for(int a=0;a<A;++a) {
            auto x=list[a][i];
            int d=failed[x.first] ? 1+failed[x.second]:0;
            total[a]+=d;
            bill[i][a]=d;
        }
        vector<vector<int>> left(C,vector<int>(A));
        auto lowest=min_element(total.begin(),total.end());
        int arm=int(lowest-total.begin());
        Item output{{},*lowest,-1,arm,arm,0,0};
        for(int c=0;c<C;++c) {
            auto& row=left[c];
            for(int i:groups[c])for(int a=0;a<A;++a)row[a]+=bill[i][a];
            int best=0,other=0;
            for(int a=1;a<A;++a) {
                if(row[a]<row[best])best=a;
                if(total[a]-row[a]<total[other]-row[other])other=a;
            }
            int fee=row[best]+total[other]-row[other];
            if(fee<output.floor) {
                output.floor=fee;output.l=best;output.r=other;output.cut=c;
            }
        }
        vector<int> chosen(n,output.r);
        if(output.cut>=0)for(int i:groups[output.cut])chosen[i]=output.l;
        vector<int> pending(n,-1);
        for(int i=0;i<n;++i){
            int a=chosen[i],d=bill[i][a];
            if(d<2)pending[i]=d==0?list[a][i].first:list[a][i].second;
        }
        // Hitting a first and a fallback are mutually exclusive. For
        // each candidate, record all actions where this candidate
        // matters and whether rejecting it costs one or two units.
        vector<vector<unsigned char>> event(n,vector<unsigned char>(A,0));
        for(int i=0;i<n;++i)if(pending[i]!=-1)for(int a=0;a<A;++a) {
            auto [u,v]=list[a][i];
            if(u==pending[i])event[i][a]=failed[v]?3:1;
            else if(v==pending[i] && failed[u])event[i][a]=2;
        }
        using Hits=array<I,4>;  // 0 absent, 1 first, 2 retry, 3 double
        vector<Hits> hits(n);
        vector<I> near(n);
        int m=output.floor;
        for(int a=0;a<A;++a)if(total[a]<=m+1) {
            if(total[a]==m){
                ++output.winners;
                for(int i=0;i<n;++i)++hits[i][event[i][a]];
            } else{
                ++output.seconds;
                for(int i=0;i<n;++i)near[i]+=event[i][a]!=0;
            }
        }
        // Use each side's polynomial in the local loss exponent.
        // The count through degree m+1 on the product requires at
        // most two nonzero bins on either side near the minimum.
        for(int c=0;c<C;++c) {
            const auto& row=left[c];
            array<int,35> P{},Q{};
            for(int a=0;a<A;++a){
                ++P[row[a]];
                ++Q[total[a]-row[a]];
            }
            I count=0,one=0;
            for(int u=0;u<=m+1;++u) {
                if(u<=m)count+=I(P[u])*Q[m-u];
                one+=I(P[u])*Q[m+1-u];
            }
            if(!count && !one)continue;
            output.winners+=count;
            output.seconds+=one;
            array<bool,16> onLeft{};
            for(int i:groups[c])onLeft[i]=true;
            for(int a=0;a<A;++a){
                int l=row[a],r=total[a]-l;
                int w1=l>m?0:Q[m-l],w2=r>m?0:P[m-r];
                int z1=l>m+1?0:Q[m+1-l],z2=r>m+1?0:P[m+1-r];
                if(!w1 && !w2 && !z1 && !z2)continue;
                for(int i=0;i<n;++i) {
                    if(pending[i]<0)continue;
                    int t=event[i][a];
                    hits[i][t]+=onLeft[i]?w1:w2;
                    if(t)near[i]+=onLeft[i]?z1:z2;
                }
            }
        }
        for(int i=0;i<n;++i)if(pending[i]>=0) {
            int id=pending[i];
            Vec x=base[id];
            I g=hits[i][1]+hits[i][2]+hits[i][3];
            verify(g>0 && g+hits[i][0]==output.winners && near[i]<=output.seconds,"marginals");
            x[16]=g*10000/output.winners;
            x[17]=(g+near[i])*10000/(output.winners+output.seconds);
            x[18]=hits[i][0]==0?10000:0;
            x[19]=hits[i][2]*10000/g;
            x[20]=hits[i][3]*10000/g;
            x[21]=2*min(x[16],10000-x[16]);
            x[22]=event[i][chosen[i]]==2?10000:0;
            x[23]=event[i][chosen[i]]==3?10000:0;
            x[24]=2*min(x[17],10000-x[17]);
            x[25]=(g==hits[i][3] && x[18] && near[i]==output.seconds)?10000:0;
            output.offered.push_back({id,x});
        }
        return output;
    }

    int play(const Law& terms) {
        vector<char> known(labels);
        vector<int> bad;
        int price=0;
        while(true) {
            auto q=cache.find(bad);
            if(q==cache.end()) q=cache.emplace(bad,compute(bad)).first;
            int ask=-1;
            I best=0;
            for(const auto& offer:q->second.offered)if(!known[offer.id]) {
                I value=0;
                for(auto [i,j,w]:terms)value+=(offer.x[i]*offer.x[j]/10000)*w;
                if(ask<0 || value>best || (value==best && rank[offer.id]<rank[ask])){
                    best=value;ask=offer.id;
                }
            }
            if(ask<0)return price;
            ++price;
            known[ask]=1;
            if(truth[ask]) {
                bad.push_back(ask);
                sort(bad.begin(),bad.end());
            }
        }
    }
};
int main(int argc,char** argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int tasks,programs;
    cin>>tasks;
    verify(tasks>0 && tasks<10000,"roster");
    vector<Batch> batches(tasks);
    for(auto& e:batches)e.init();
    if(argc==2 && string(argv[1])=="states") {
        int k;
        cin>>k;
        for(int i=0;i<k;++i){
            int pos,size;cin>>pos>>size;
            vector<int> known(size);
            for(int& id:known)cin>>id;
            Item z=batches.at(pos).compute(known);
            cout<<z.floor<<" "<<z.cut<<" "<<z.l<<" "<<z.r<<" "<<z.winners<<" "<<z.seconds<<" "<<z.offered.size();
            for(auto& t:z.offered){
                cout<<" "<<t.id;
                for(auto x:t.x)cout<<" "<<x;
            }
            cout<<"\n";
        }
        return 0;
    }
    verify(argc==1 || (argc==2 && string(argv[1])=="permuted"),"invalid mode");
    if(argc==2)for(auto& e:batches) {
        auto old=e.truth;
        for(int j=0;j<e.labels;++j)e.truth[j]=old[e.rank[j]];
    }
    cin>>programs;
    verify(programs>0 && programs<10000,"bad program count");
    vector<Law> policy(programs);
    vector<int> high(programs),low(programs);
    for(int j=0;j<programs;++j) {
        int terms;cin>>low[j]>>high[j]>>terms;
        verify(terms>=0 && terms<=8,"bad expression");
        for(int k=0;k<terms;++k) {
            int a,b;I v;cin>>a>>b>>v;
            verify(cin && 0<=a && a<=b && b<26 && abs(v)<(I(1)<<41),"score scale");
            policy[j].emplace_back(a,b,v);
        }
    }
    string extra;
    verify(!(cin>>extra),"trailing data");
    for(int k=0;k<tasks;++k) {
        auto& e=batches[k];
        vector<int> costs;
        for(int j=0;j<programs;++j)if(low[j]<=e.level && e.level<=high[j])
            costs.push_back(e.play(policy[j]));
        cout<<k<<" "<<e.cache.size();
        for(int val:costs)cout<<" "<<val;
        cout<<endl;
        e.cache.clear();
    }
}
