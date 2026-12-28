// Explore every answer branch over the compact quadratic prior.
// No row reduction is needed for counting misses. Every distinguishing
// pulse is independent of all recorded equalities. Unanimous successes
// add no misses and never change the population.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <map>
#include <numeric>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>
using namespace std;

constexpr int N=73, M=15;
constexpr int base=128;
using Terms=array<int,M>;
using Series=array<int,N>;
using Profile=array<uint16_t,N>;

void insist(bool ok) {
    if(!ok) throw logic_error("invalid cancellation census");
}
vector<Terms> lab;

void add_lab(int p,int q,int hi) {
    for(int n=2;n<=hi;++n) for(int i=0;i<n;++i) {
        lab.push_back({1,n,i,p,q,n*n,n*i,n*p,n*q,i*i,i*p,i*q,p*p,p*q,q*q});
    }
}

struct Form {
    Series v{};
    int factor=0;
};
vector<Form> forms[4];
void make(int k,int left,int total,Terms& w) {
    if(left==0) {
        Form f;
        for (int t=0;t<N;++t) {
            f.v[t]=inner_product(w.begin(),w.end(),lab[t].begin(),0);
            if (!f.v[t] || (t==0 && f.v[t]<0)) return;
        }
        for (int x:w) f.factor=gcd(f.factor,x);
        forms[total].push_back(f);
        return;
    }
    for(int j=k;j<M;++j) for(int v=-left;v<=left;++v) if(v) {
        w[j]=v;
        make(j+1,left-abs(v),total,w);
        w[j]=0;
    }
}

struct World {
    Profile response{};
    int mass;
};

struct Price {
    int labels=0, members=0, largest=0, n=0;
    int64_t calls=0, misses=0;
    vector<int> error,steps;
    map<int,int> hist;
    explicit Price(int k):error(k,-1),steps(k,-1){}
    void record(int w,int mass,int fail,int height) {
        insist(error[w]==-1);
        ++labels;
        members+=mass;
        steps[w]=height;
        error[w]=fail;
        calls+=mass*height;
        misses+=mass*fail;
        largest=max(largest,fail);
        n=max(n,height);
        hist[fail]+=mass;
    }
};

struct Tree {
    vector<World> worlds;
    int freq[base*base]={};
    int used[base*base]={};

    void populate(){
        map<Profile,int> groups;
        Terms w{};
        for(int a=1;a<=3;++a)make(0,a,a,w);
        for (int a=1;a<=3;++a)for(int b=1;b<=4-a;++b)
            for(auto& x:forms[a])for(auto& y:forms[b]) {
                if(gcd(x.factor,y.factor)!=1) continue;
                Profile label{};
                bool valid=true;
                for(int i=0;i<N;++i){
                    int u=x.v[i], v=y.v[i], g=gcd(u,v);
                    if (u*v<0) {valid=false;break;}
                    u=abs(u)/g; v=abs(v)/g;
                    insist(u>0 && v>0 && u<base && v<base);
                    label[i]=uint16_t(u*base+v);
                }
                if(valid)++groups[label];
            }
        for(auto& t:groups)worlds.push_back({t.first,t.second});
    }

    void descend(Price& bill, const vector<int>& ids, int mode, int height=0, int fails=0){
        if(ids.size()==1){
            bill.record(ids[0],worlds[ids[0]].mass,fails,height);
            return;
        }
        int total=0;
        for(int j:ids) total+=worlds[j].mass;
        int pick=-1, pulse=-1;
        tuple<int,int,int,int> best{};
        for(int j=0;j<N;++j){
            int n=0;
            for(int id:ids) {
                int key=worlds[id].response[j];
                if(!freq[key]) used[n++]=key;
                freq[key]+=worlds[id].mass;
            }
            for(int i=0;i<n;++i) {
                int key=used[i], count=freq[key];
                freq[key]=0;
                if(n==1) continue;
                int a=key/base,b=key%base;
                auto score=make_tuple(mode==1?abs(total-2*count):total-count,a+b,j,a);
                if(pick<0 || score<best){
                    pick=j; pulse=key; best=score;
                }
            }
            if(mode==2 && pick>=0) break;
        }
        insist(pick>=0);
        vector<int> hit,miss;
        for(int id:ids)(worlds[id].response[pick]==pulse?hit:miss).push_back(id);
        insist(!hit.empty() && !miss.empty());
        descend(bill,hit,mode,height+1,fails);
        descend(bill,miss,mode,height+1,fails+1);
    }

    void evaluate(bool balanced){
        if(balanced)for(auto& w:worlds)w.mass=1;
        vector<int> ids(worlds.size());
        iota(ids.begin(),ids.end(),0);
        vector<Price> bills;
        const vector<string> labels={"gain","split","ordered"};
        cout<<"distribution "<<(balanced?"tables":"programs")<<"\n";
        for(int i=0;i<3;++i){
            bills.emplace_back(int(worlds.size()));
            Price& b=bills.back();
            descend(b,ids,i);
            insist(b.labels==int(ids.size()) && (balanced || b.members==37429));
            cout<<labels[i]<<" "<<b.labels<<" "<<b.members<<" "<<b.calls<<" "<<b.misses
                <<" "<<b.n<<" "<<b.largest<<" histogram";
            for(auto [k,v]:b.hist)cout<<" "<<k<<":"<<v;
            cout<<"\n";
        }
        for(int h=1;h<=2;++h) {
            int win=0,tie=0,loss=0;
            for(int j:ids){
                int diff=bills[0].error[j]-bills[h].error[j];
                (diff<0?win:(diff>0?loss:tie))+=worlds[j].mass;
            }
            cout<<"gain-vs-"<<labels[h]<<" "<<win<<" "<<tie<<" "<<loss<<"\n";
        }
    }
};

int main() {
    add_lab(2,1,5);add_lab(1,2,5);
    add_lab(3,1,4);add_lab(2,3,4);
    add_lab(1,4,4);add_lab(3,2,4);add_lab(4,3,4);
    insist(lab.size()==N);
    Tree t;
    t.populate();
    t.evaluate(false);
    t.evaluate(true);
}
