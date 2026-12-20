// Construct a graph module under a fixed number of inverse attempts.
// The objective is evaluated with a separate triangular table of counts.
// This file supports only the registered learned checkpoints.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using namespace std;
using Scalar=int64_t;
using Row=array<Scalar,21>;
constexpr int budget=960799;
constexpr array<int,7> milestones={1,10,100,1000,10000,100000,budget};
Scalar choose[21][21];

void check(bool flag,const char* why) {
    if(!flag) throw invalid_argument(why);
}

void emit(const Row &x,int n) {
    cout<<'[';
    for(int i=0;i<n;++i) cout<<(i?",":"")<<x[i];
    cout<<']';
}

struct Scan {
    int w[7]{};
    int direction=-1,clip=0;
    // At h=0 the -|x|-1[x=0] checkpoint has either no integer
    // preimage or multiple preimages. A constant site is also unusable.
    bool invertible=false;
    void prepare() {
        bool linear=true;
        for(int i=2;i<7;++i) linear=linear && w[i]==0;
        bool early=w[0]==0 && w[1]==0 && w[2]==0 && w[3]==-1 &&
                   w[4]==0 && w[5]==0 && w[6]==-1;
        check(linear || early,"unsupported checkpoint");
        check(abs(direction)==1 && clip>=0 && clip<=6,"scan metadata");
        check(abs(w[0])<=1 && abs(w[1])<=1,"invalid linear program");
        invertible=linear && abs(w[1])==1;
    }
    bool apply(Row &row,int n,int k) const {
        if(!invertible) return false;
        for(int stage=0;stage<k;++stage,++n) {
            // Solve target = w[0]*previous + w[1]*input in scan order,
            // with an appended terminal zero. Write in reverse dependency
            // order so the operation can run in place.
            if(direction==-1) {
                for(int j=n;j>=0;--j) {
                    Scalar y=j?row[j-1]:0, h=j==n?0:row[j];
                    if(clip && llabs(y)>=clip) return false;
                    row[j]=(y-w[0]*h)*w[1];
                }
            } else {
                Scalar h=0;
                for(int j=0;j<=n;++j) {
                    Scalar y=j==n?0:row[j];
                    if(clip && llabs(y)>=clip) return false;
                    row[j]=(y-w[0]*h)*w[1];
                    h=y;
                }
            }
        }
        return true;
    }
};

// Independent analytic arm. No learned coefficients.
Row analytic(const Row &q,int n,int k) {
    Row row{};
    for(int j=0;j<n;++j) for(int i=0;i<=k;++i)
        row[j+i]+=q[j]*choose[k][i]*(i%2?-1:1);
    return row;
}

struct Candidate {
    int r=0;
    Scalar cost=0,scale=0,delta=0;
    Row x{},proposal{};
    int index=0;
    bool better(const Candidate &b) const {
        if(!cost) return false;
        if(!b.cost || cost!=b.cost) return !b.cost || cost<b.cost;
        if(r!=b.r) return r<b.r;
        return x<b.x;
    }
    void print(int k,const string &kind) const {
        if(!cost) {cout<<"null";return;}
        cout<<"{\"trial\":"<<index<<",\"r\":"<<r<<",\"cost\":"<<cost
            <<",\"scale\":"<<scale<<",\"delta\":"<<delta<<",\"primitive\":";
        emit(x,r+1);
        cout<<",\"proposal\":";
        emit(proposal,kind=="direct"?r+1:kind=="steps"?k:r-k+1);
        cout<<'}';
    }
};

struct Counts {
    int tested=0,produced=0,valid=0;
    void print() const {
        cout<<"{\"attempts\":"<<tested<<",\"produced\":"<<produced<<",\"valid\":"<<valid<<'}';
    }
};

struct Solver {
    int k;
    string kind;
    Scan scan;
    Counts total;
    Candidate best;
    vector<Candidate> records,snapshots,by_width;
    vector<Counts> costs;
    mt19937_64 random;
    Solver(int depth,string method,uint64_t seed):k(depth),kind(method),random(seed) {}
    int pick(int m) {return int(random()%uint64_t(m));}
    // Every arm pays for the same exact feasibility and objective test.
    // Values are bounded by 32*2^14 for the adaptive argument and
    // 2^14 for the unequal steps. Intermediate sums fit int64.
    bool evaluate(Candidate &c) {
        Row &x=c.x;
        const int r=c.r;
        for(int j=0;j<=k;++j) {
            Scalar s=0;
            for(int i=j;i<=r;++i) s+=choose[i][j]*x[i];
            if((s!=0)!=(j==k)) return false;
        }
        Scalar g=0;
        for(int i=0;i<=r;++i) g=gcd(g,x[i]);
        check(g>0,"zero profile");
        for(int i=0;i<=r;++i) if(x[i]) {if(x[i]<0)g=-g;break;}
        Scalar mass=0,weighted=0,f=r;
        for(int i=0;i<=r;++i) {
            x[i]/=g;
            f=gcd(f,i*x[i]);
            mass+=llabs(x[i]);
            weighted+=i*llabs(x[i]);
        }
        c.scale=r/f;
        check((weighted*c.scale)%r==0 && !(mass%2),"scale");
        c.delta=weighted*c.scale/r-mass*c.scale/2;
        c.cost=2*r+mass*c.scale+2*llabs(c.delta);
        return true;
    }
    void observe(Candidate &c,bool produced,Candidate &local,Counts &current) {
        ++total.tested;
        ++current.tested;
        c.index=total.tested;
        if(produced) {
            ++total.produced;
            ++current.produced;
            if(evaluate(c)) {
                ++total.valid;
                ++current.valid;
                if(c.better(local)) local=c;
                if(c.better(best)) {
                    best=c;
                    records.push_back(c);
                }
            }
        }
        if(snapshots.size()<milestones.size() && total.tested==milestones[snapshots.size()])
            snapshots.push_back(best);
    }
    // The autonomous baseline keeps a population of validated arguments
    // within each width. Selection can use only scores already obtained.
    struct Parent {
        Scalar cost;
        Row q;
        bool operator<(const Parent &b) const {
            return cost<b.cost || (cost==b.cost && q<b.q);
        }
    };
    using Pool=vector<Parent>;
    Row variation(const Pool &elite,int n,int step) {
        Row x{};
        if(!step) {x[0]=1;return x;}
        if(step==1) {
            for(int j=0;j<n;++j) x[j]=choose[n-1][j];
            return x;
        }
        int mode=pick(10);
        if(elite.empty() || mode==0) {
            for(int i=0;i<n;++i) x[i]=pick(17)-8;
            return x;
        }
        auto select=[&](){return min(pick(int(elite.size())),pick(int(elite.size())));};
        x=elite[select()].q;
        if(mode==1) {
            const Row &y=elite[select()].q;
            for(int j=0;j<n;++j) if(pick(2)) x[j]=y[j];
        } else if(mode==2) {
            for(int j=0;j<n/2;++j) x[n-1-j]=x[j];
        } else {
            int changes=mode<7?1:1+pick(n);
            for(int j=0;j<changes;++j) {
                int index=pick(n);
                x[index]+=((pick(2)==0)?1:-1)*(mode==9?1+pick(8):1);
                x[index]=min(Scalar(32),max(Scalar(-32),x[index]));
            }
        }
        return x;
    }
    void retain(Pool &pool,const Candidate &c) {
        if(!c.cost || (pool.size()>=24 && c.cost>pool.back().cost)) return;
        Parent next{c.cost,c.proposal};
        auto place=lower_bound(pool.begin(),pool.end(),next);
        if(place!=pool.end() && place->q==next.q) return;
        pool.insert(place,next);
        if(pool.size()>24) pool.pop_back();
    }
    void partitions(int index,int low,int left,Row &parts,Candidate &local,Counts &stats) {
        if(index==k) {
            if(left!=0) return;
            Candidate c;
            c.proposal=parts;
            c.x[0]=1;
            for(int j=0;j<k;++j) {
                c.r+=int(parts[j]);
                for(int i=c.r;i>=parts[j];--i) c.x[i]-=c.x[i-int(parts[j])];
            }
            observe(c,true,local,stats);
            return;
        }
        for(int j=low;j*(k-index)<=left;++j) {
            parts[index]=j;
            partitions(index+1,j,left-j,parts,local,stats);
        }
    }
    void run() {
        int span=1;
        for(int n=1;n<=7;++n) {
            span*=7;
            int r=k+n-1;
            Candidate local;
            Counts stats;
            Pool elite;
            if(kind=="steps") {
                Row init{};
                partitions(0,1,r,init,local,stats);
            } else {
                for(int t=0;t<span;++t) {
                    Candidate c;
                    c.r=r;
                    bool produced=true;
                    if(kind=="direct") {
                        for(int j=1;j<=r;++j) {
                            c.x[j]=pick(7)-3;
                            c.x[0]-=c.x[j];
                        }
                        c.proposal=c.x;
                    } else if(kind=="adaptive") {
                        c.proposal=variation(elite,n,t);
                        c.x=analytic(c.proposal,n,k);
                    } else {
                        int z=t;
                        for(int j=n-1;j>=0;--j,z/=7) c.proposal[j]=z%7-3;
                        if(kind=="inverse") {
                            c.x=c.proposal;
                            produced=scan.apply(c.x,n,k);
                        } else c.x=analytic(c.proposal,n,k);
                    }
                    observe(c,produced,local,stats);
                    if(kind=="adaptive") retain(elite,c);
                }
            }
            by_width.push_back(local);
            costs.push_back(stats);
        }
        check(kind=="steps" || total.tested==budget,"proposal budget");
    }
    void render() {
        auto list=[&](const vector<Candidate> &items) {
            cout<<'[';
            for(size_t i=0;i<items.size();++i) {
                if(i) cout<<',';
                items[i].print(k,kind);
            }
            cout<<']';
        };
        cout<<"{\"k\":"<<k<<",\"method\":\""<<kind<<"\",\"work\":";
        total.print();
        cout<<",\"best\":";
        best.print(k,kind);
        cout<<",\"by_width\":";
        list(by_width);
        cout<<",\"costs\":[";
        for(size_t i=0;i<costs.size();++i) {
            if(i) cout<<',';
            costs[i].print();
        }
        cout<<"],\"improvements\":";
        list(records);
        cout<<",\"checkpoints\":";
        list(snapshots);
        cout<<"}\n";
    }
};
}

int main() {
    for(int i=0;i<=20;++i) {
        choose[i][0]=choose[i][i]=1;
        for(int j=1;j<i;++j) choose[i][j]=choose[i-1][j-1]+choose[i-1][j];
    }
    int k;
    string method;
    uint64_t seed;
    check(bool(cin>>k>>method>>seed) && k>=2 && k<=14,"k out of range");
    check(method=="inverse" || method=="adaptive" || method=="direct" ||
          method=="analytic" || method=="steps","unknown method");
    Solver solver(k,method,seed);
    if(method=="inverse") {
        for(int &x:solver.scan.w) check(bool(cin>>x),"weight");
        check(bool(cin>>solver.scan.direction>>solver.scan.clip),"metadata");
        solver.scan.prepare();
    }
    solver.run();
    solver.render();
}
