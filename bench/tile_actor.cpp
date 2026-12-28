// A separate process receives one frozen rule and anonymous schedules.
// Its only contact with the calibration table is a single returned bit
// for an ID it has already named. No state survives between groups.
#include "../src/replacements.hpp"
#include <ctime>
#include <iostream>
#include <string>
#include <tuple>

namespace {
using namespace committee;
using std::cin;
using std::cout;
using std::vector;
using Key=std::array<Count,7>;

struct Policy {
    std::string kind;
    vector<std::tuple<int,int,Count>> law;
    bool count=false,replace=false;
    void read() {
        int size;
        cin>>kind>>size;
        replace=kind=="impact" || kind=="hybrid";
        count=kind=="hybrid";
        check(cin && (replace || kind=="weights" || kind=="memory"),"unknown decision");
        check(size>=0 && size<=32 && (kind=="weights" || size==0),"parameters");
        for(int k=0;k<size;++k) {
            int i,j;Count w;
            cin>>i>>j>>w;
            check(cin && 0<=i && i<=j && j<F && w && -(Count(1)<<40)<=w && w<=(Count(1)<<40),"term");
            count|=j>=16;
            law.emplace_back(i,j,w);
        }
    }
    Count eval(const Features& x) const {
        Count value=0;
        for(auto [i,j,w]:law)value+=w*(x[i]*x[j]/unit);
        return value;
    }
};

void solve(const Input& x,const Policy& p,const vector<int>& memory) {
    const auto start=std::clock();
    vector<int> rejected;
    vector<unsigned char> bought(x.tests,0);
    int used=0,round=0,probes=0;
    for(;;) {
        State z{};
        Responses alt;
        if(p.count || !p.replace) z=x.compute(rejected,p.count);
        if(p.replace) alt=replacements(x,rejected);
        if(p.replace && !p.count) {
            auto m=alt.centre;
            z.loss=m.loss;z.cut=m.cut;z.left=m.left;z.right=m.right;
            for(int i=0;i<x.n;++i)if(alt.pending[i]>=0) {
                int j=alt.pending[i];
                z.offers.push_back({j,x.fixed[j]});
            }
        }
        ++round;
        cout<<"P "<<z.loss<<" "<<z.cut<<" "<<z.left<<" "<<z.right<<"\n";
        vector<Key> order;
        int row=0;
        for(const auto& offer:z.offers) {
            const auto& v=offer.x;
            int q=offer.test;
            if(bought[q])continue;
            Key key{};
            if(p.replace) {
                while(row<x.n && alt.pending[row]!=q)++row;
                check(row<x.n,"inconsistent offer");
                int jump=alt.after[row].loss-z.loss;
                ++probes;
                if(p.count) {
                    check(v[18]+v[25]==jump*unit,"lookahead disagreement");
                    key={-jump,-v[16],-v[17],-alt.moved[row],v[13],0,0};
                } else key={-jump,-alt.moved[row],v[13],0,0,0,0};
            } else {
                key[0]=p.kind=="memory"?-memory[q]:-p.eval(v);
            }
            key[5]=x.rank[q];key[6]=q;
            order.push_back(key);
        }
        std::sort(order.begin(),order.end());
        bool changed=false;
        for(auto k:order) {
            int test=int(k[6]);
            check(!bought[test],"repeated test");
            cout<<"Q "<<test<<std::endl;
            int verdict;
            cin>>verdict;
            check(cin && (verdict==0 || verdict==1),"one bit");
            bought[test]=1;
            ++used;
            if(verdict) {
                rejected.push_back(test);
                changed=true;
                break;
            }
        }
        if(!changed)break;
    }
    cout<<"D "<<round<<" "<<used<<" "<<probes<<" "<<std::clock()-start<<" "<<CLOCKS_PER_SEC<<std::endl;
}
} // namespace

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    Policy p;
    p.read();
    int count;
    std::cin>>count;
    committee::check(std::cin && count>0 && count<=1000,"group count");
    for(int i=0;i<count;++i) {
        committee::Input x;
        x.read(std::cin);
        std::vector<int> external;
        if(p.kind=="memory") {
            external.resize(x.tests);
            for(int& v:external) {
                std::cin>>v;
                committee::check(std::cin && v>=0 && v<=10000,"frequency");
            }
        }
        solve(x,p,external);
    }
    std::string junk;
    committee::check(!(std::cin>>junk),"trailing records");
}
