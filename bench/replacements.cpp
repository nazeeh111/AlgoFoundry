// Sensitivity checks and paired CPU measurements for exact one-step lookahead.
// Read the published lesson format on stdin. Evaluators cannot see verdicts.
#include "../src/replacements.hpp"
#include <ctime>
#include <iostream>
#include <string>
#include <tuple>

namespace {
using namespace committee;
using std::vector;
struct Task {
    Input batch;
    std::string source,key;
    vector<int> truth;
    void read() {
        int level;
        std::cin>>source>>key>>level;
        batch.read(std::cin);
        truth.resize(batch.tests);
        for(int& y:truth) {
            std::cin>>y;
            check(std::cin && (y==0 || y==1),"label");
        }
    }
};

bool same(const State& a,const Solution& b) {
    return Solution{a.loss,a.cut,a.left,a.right}==b;
}

int certify(const Input& b,vector<int> bad,const Responses& joint) {
    State z=b.compute(bad);
    Responses solo=replacements(b,bad,true);
    check(same(z,joint.centre) && joint.centre==solo.centre,"lower bound");
    unsigned entries=0;
    for(int i=0;i<b.n;++i) {
        int x=joint.pending[i];
        check(x==solo.pending[i],"different test");
        if(x<0)continue;
        const auto& offer=z.offers.at(entries++);
        check(x==offer.test,"offered ID");
        const auto& alt=joint.after[i];
        check(alt==solo.after[i],"different alternative");
        bad.push_back(x);
        auto replay=b.compute(bad,false);
        bad.pop_back();
        check(same(replay,alt),"cold refit");
        check((alt.loss-z.loss)*unit==offer.x[18]+offer.x[25],"unanimity");
        int moved=0;
        for(int r=0;r<b.n;++r) {
            auto pair_at=[&](const State& s) {
                bool left=s.cut<0 || (b.sides[s.cut]&(Mask(1)<<r));
                auto& h=b.actions[left?s.left:s.right];
                return std::make_pair(h.a[r],h.b[r]);
            };
            moved+=pair_at(z)!=pair_at(replay);
        }
        check(joint.moved[i]==moved && solo.moved[i]==moved,"movement");
    }
    check(entries==z.offers.size(),"offer count");
    return int(entries);
}

void synthetic() {
    // Arbitrary ordered pairs and arbitrary nonempty cuts. Visit all
    // disclosed subsets, including empty and fully rejected rows.
    unsigned long long seed=1300297;
    auto pick=[&](int n){
        seed=(seed*48271)%2147483647;
        return int(seed%n);
    };
    int checked=0,states=0;
    bool two=false;
    for(int rep=0;rep<48;++rep) {
        Input x;
        x.n=1+rep%4;
        x.tests=x.n*3;
        x.fixed.resize(x.tests);
        x.actions.resize(1+pick(15));
        for(auto& h:x.actions)for(int i=0;i<x.n;++i) {
            int j=pick(3);
            h.a[i]=i*3+j;
            h.b[i]=i*3+(j+1+pick(2))%3;
        }
        int cuts=pick(4*(x.n-1)+1);
        for(int i=0;i<cuts;++i)x.sides.push_back(1+pick((1<<x.n)-2));
        for(int mask=0;mask<(1<<x.tests);++mask) {
            vector<int> bad;
            for(int j=0;j<x.tests;++j)if(mask>>j&1)bad.push_back(j);
            const auto z=replacements(x,bad);
            ++states;
            checked+=certify(x,bad,z);
            for(int i=0;i<x.n;++i)if(z.pending[i]>=0) {
                auto old=z.centre.select(x,i);
                auto now=z.after[i].select(x,i);
                two|=z.after[i].loss==z.centre.loss+2 && old!=now;
            }
        }
    }
    check(two,"third level witness missing");
    std::cout<<"synthetic "<<states<<" "<<checked<<std::endl;
}

struct Run {
    vector<int> purchases;
    int visits=0,answers=0,last=0;
};
Run execute(const Task& task,bool separate,bool verify) {
    const Input& x=task.batch;
    vector<bool> bought(x.tests);
    vector<int> bad;
    Run record;
    for(;;) {
        auto z=replacements(x,bad,separate);
        ++record.visits;
        if(verify)record.answers+=certify(x,bad,z);
        record.last=z.centre.loss;
        // The ordering sees only masks of past rejections and the
        // public data. Reuse the same score until a rejection occurs.
        vector<std::tuple<int,int,int,int,int>> order;
        for(int i=0;i<x.n;++i) {
            int p=z.pending[i];
            if(p>=0 && !bought[p])
                order.emplace_back(-z.after[i].loss,-z.moved[i],x.fixed[p][13],x.rank[p],p);
        }
        std::sort(order.begin(),order.end());
        bool retry=false;
        for(const auto& candidate:order) {
            int test=std::get<4>(candidate);
            check(!bought[test],"repeated");
            bought[test]=true;
            record.purchases.push_back(test);
            if(task.truth[test]) {
                bad.push_back(test);
                retry=true;
                break;
            }
        }
        if(!retry)return record;
    }
}

void replay(const vector<Task>& tasks) {
    for(const auto& t:tasks) {
        auto record=execute(t,false,true);
        std::cout<<t.source<<" "<<t.key<<" "<<record.visits<<" "<<record.answers<<" "<<record.last;
        for(auto test:record.purchases)std::cout<<" "<<test;
        std::cout<<std::endl;
    }
}

void speed(const vector<Task>& tasks) {
    vector<Run> expected;
    for(auto& t:tasks)expected.push_back(execute(t,false,false));
    for(int round=0;round<8;++round)for(int slot=0;slot<2;++slot) {
        bool single=(round+slot)%2;
        auto start=std::clock();
        int offers=0;
        for(unsigned i=0;i<tasks.size();++i) {
            Run now=execute(tasks[i],single,false);
            check(now.purchases==expected[i].purchases && now.last==expected[i].last,"trace");
            offers+=int(now.purchases.size());
        }
        auto end=std::clock();
        std::cout<<round<<" "<<(single?"separate":"joint")<<" "<<offers<<" "
                 <<(end-start)<<" "<<CLOCKS_PER_SEC<<std::endl;
    }
}
} // namespace

int main(int argc,char** argv) {
    using namespace committee;
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    check(argc==2,"expected synthetic, check or speed");
    std::string mode=argv[1];
    if(mode=="synthetic") {synthetic();return 0;}
    int size=0;
    std::cin>>size;
    check(size>0 && size<=10000,"invalid sample");
    std::vector<Task> tasks(size);
    for(auto& t:tasks)t.read();
    std::string extra;
    check(!(std::cin>>extra),"trailing data");
    if(mode=="check")replay(tasks);
    else if(mode=="speed")speed(tasks);
    else check(false,"unknown mode");
}
