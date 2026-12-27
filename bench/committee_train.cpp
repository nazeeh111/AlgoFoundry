// Offline coordinate updates using empirical cost. Simulate a complete
// experiment, with the experiment selector receiving no prices. Reuse
// the current rejection set between proposals that agree on its prefix.
#include "../src/committee.hpp"
#include <array>
#include <ctime>
#include <iostream>
#include <map>
#include <string>
#include <tuple>
#include <utility>
#include <vector>
using namespace std;
using namespace committee;

using Term=pair<int,int>;
struct Rule {
    map<Term,Count> weights;
    Count value(const Features& x) const {
        Count v=0;
        for (const auto& e:weights) {
            int j=e.first.first,k=e.first.second;
            v+=e.second*(x[j]*x[k]/unit);
        }
        return v;
    }
    Rule next(Term term,int tick) const {
        Rule out;
        Count largest=1;
        for (const auto& e:weights) {
            largest=max(largest,abs(e.second));
            out.weights[e.first]=8*e.second;
        }
        out.weights[term]+=largest*tick;
        if (!out.weights[term]) out.weights.erase(term);
        Count d=0;
        for (const auto& e:out.weights) d=gcd(d,e.second);
        for (auto& e:out.weights) e.second/=d;
        for (auto& e:out.weights) check(abs(e.second)<=Count(1)<<40,"weight overflow");
        return out;
    }
    void print() const {
        cout<<weights.size();
        for (auto& e:weights) cout<<" "<<e.first.first<<" "<<e.first.second<<" "<<e.second;
    }
};

struct Record {
    Input batch;
    vector<bool> negative;
    string part,name;
    int level=0;
    map<vector<int>,State> cache;
    Count visits=0;
    void load() {
        cin>>part>>name>>level;
        batch.read(cin);
        for (int i=0;i<batch.tests;++i) {
            int flag=-1;
            cin>>flag;
            check(flag==0 || flag==1,"trial verdict");
            negative.push_back(flag);
        }
    }
    const State& get(const vector<int>& D) {
        ++visits;
        auto it=cache.find(D);
        if (it!=cache.end()) return it->second;
        check(cache.size()<65000,"excessive per-case states");
        return cache.emplace(D,batch.compute(D)).first->second;
    }
    int evaluate(const Rule& rule) {
        vector<int> D;
        vector<bool> observed(batch.tests);
        int cost=0;
        while (true) {
            const State& node=get(D);
            // Priority is unaffected by paying a success. Select the
            // first rejection and count all successes before it exactly.
            using Key=pair<Count,int>;
            Key winner{numeric_limits<Count>::max(),batch.tests};
            int rejected=-1;
            array<Key,N> scores{};
            unsigned size=0;
            for (const auto& item:node.offers) {
                auto id=item.test;
                auto s=Key{-rule.value(item.x),batch.rank[id]};
                scores[size++]=s;
                if (negative[id] && s<winner) {
                    winner=s;
                    rejected=id;
                }
            }
            for (unsigned j=0;j<size;++j) {
                int id=node.offers[j].test;
                if (scores[j]<winner && !observed[id]) {
                    check(!negative[id],"unpaid higher failure");
                    observed[id]=true;
                    ++cost;
                }
            }
            if (rejected<0) return cost;
            check(!observed[rejected],"duplicate failure");
            observed[rejected]=true;
            D.insert(lower_bound(D.begin(),D.end(),rejected),rejected);
            ++cost;
        }
    }
};

struct Update {
    int i,j,tick;
    Rule proposal;
    vector<int> by_group;
    int paid=0;
    tuple<int,int,int,int,int,int,int> order() const {
        return make_tuple(paid,tick!=0,int(proposal.weights.size()),int(i!=0),
                          i*F+j,abs(tick),tick);
    }
};
constexpr array<int,12> steps{-32,-16,-8,-4,-2,-1,1,2,4,8,16,32};
void train(vector<Record>& jobs,string model) {
    bool known=false;
    for (auto mode:{"support","linear","static","fresh","reversed","growing","permuted"})
        known|=mode==model;
    check(known,"unknown model");
    Rule now;
    int last=0;
    bool fixed=model=="static";
    if (model=="permuted") {
        // A deterministic within-episode label permutation. Preserve
        // the count of positives and the released test tie order.
        for (auto& item:jobs) {
            auto old=item.negative;
            for (int i=0;i<item.batch.tests;++i)
                item.negative[i]=old[item.batch.rank[i]];
        }
    }
    for (int round=0;round<7;++round) {
        clock_t start=clock();
        vector<int> cases;
        for (int a=0;a<int(jobs.size());++a) {
            auto level=jobs[a].level;
            if (model=="reversed") level=6-level;
            if (model=="fresh" ? level==round:level<=round) cases.push_back(a);
        }
        if (model=="fresh") {now=Rule{};last=0;}
        vector<Update> updates;
        updates.push_back({0,0,0,now,{}});
        for (int k=1;k<(fixed ? 16:F);++k) {
            if (model=="support" && k<16) continue;
            for (int step:steps) updates.push_back({0,k,step,now.next({0,k},step),{}});
            if (last && !fixed && model!="linear" && model!="support") {
                int a=min(last,k),b=max(last,k);
                for (int step:steps) updates.push_back({a,b,step,now.next({a,b},step),{}});
            }
        }
        Count fits=0,runs=0;
        int maximum=0;
        for (int id:cases) {
            auto& job=jobs[id];
            job.visits=0;
            for (auto& u:updates) {
                int x=job.evaluate(u.proposal);
                u.by_group.push_back(x);
                u.paid+=x;
            }
            fits+=job.cache.size();
            maximum=max(maximum,int(job.cache.size()));
            runs+=job.visits;
            job.cache.clear();
        }
        const auto& chosen=*min_element(updates.begin(),updates.end(),
            [](const auto& x,const auto& y){return x.order()<y.order();});
        cout<<"level "<<round<<" "<<cases.size()<<" "<<updates.size()<<" "<<fits<<" "
            <<runs<<" "<<maximum<<" "<<chosen.paid<<" "<<chosen.i<<" "<<chosen.j<<" "<<chosen.tick<<" ";
        chosen.proposal.print();
        cout<<endl;
        for (const auto& u:updates) {
            cout<<"curve "<<u.i<<" "<<u.j<<" "<<u.tick;
            for (int x:u.by_group) cout<<" "<<x;
            cout<<"\n";
        }
        if (chosen.tick) {
            // Keep the endpoint introduced by this update for the next
            // interaction. Canonical order makes the choice unambiguous.
            last=chosen.j;
            now=chosen.proposal;
        }
        cerr<<model<<" "<<round<<" "<<cases.size()<<" "<<fits<<" "
            <<updates[0].paid<<" -> "<<chosen.paid<<" "<<chosen.i<<" "<<chosen.j<<" "
            <<chosen.tick<<" "<<double(clock()-start)/CLOCKS_PER_SEC<<endl;
    }
}
int main(int argc,char** argv) {
    check(argc==2,"specify model");
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int count=0;
    cin>>count;
    check(count>0 && count<=10000,"lesson count");
    vector<Record> jobs(count);
    for (auto& j:jobs) j.load();
    string junk;
    check(!(cin>>junk),"trailing data");
    train(jobs,argv[1]);
    cout<<"OK"<<endl;
}
