// Independent verification by executing a complete online experiment trace.
// Each replay covers exactly the consecutive ticks at which the selected
// queries (including successful ones, in order) win every score comparison.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <tuple>
#include <unordered_map>
#include <vector>

using namespace std;
using Score = int64_t;
constexpr int N=12, W=16, D=4, SCALE=16384, EDGE=4*SCALE;
using Weights = array<Score,W>;
using Offer = array<int,N>;
using Descriptor = array<int,D>;
struct Pairing { Offer first{}, second{}; };
struct Compressed {
    Offer next{};
};
struct Trial {
    int failure, rank;
    Weights x;
};

void check(bool ok) {
    if (!ok) throw runtime_error("invalid query replay");
}

struct Episode {
    int n=0, count=0;
    vector<Trial> tests;
    vector<Pairing> actions;
    array<Descriptor,N> inputs{};
    array<Offer,D> permutation{};
    vector<tuple<int,int,int>> gaps;
    unordered_map<string,Compressed> cache;
    int solves=0;

    void read() {
        int m;
        cin >> n >> count >> m;
        check(cin && n>=1 && n<=N && count>0 && m>0);
        for (int i=0; i<n; ++i)
            for (auto& v:inputs[i]) cin >> v;
        tests.resize(count);
        for (auto& t:tests) {
            cin >> t.failure >> t.rank;
            check((t.failure==0 || t.failure==1) && 0<=t.rank && t.rank<count);
            for (auto& x:t.x) {
                cin >> x;
                check(x>=0 && x<=10000);
            }
        }
        actions.resize(m);
        for (auto& a:actions) {
            for (int i=0; i<n; ++i) {
                int& p=a.first[i];
                int& q=a.second[i];
                cin >> p >> q;
                check(0<=p && p<count && 0<=q && q<count && p!=q);
            }
        }
        check(bool(cin));
        for (int j=0; j<D; ++j) {
            auto& p=permutation[j];
            iota(p.begin(),p.end(),0);
            stable_sort(p.begin(),p.begin()+n,[&](int a,int b) { return inputs[a][j]<inputs[b][j]; });
            for (int k=1; k<n; ++k) {
                if (inputs[p[k-1]][j]<inputs[p[k]][j]) gaps.emplace_back(abs(2*k-n),j,k);
            }
        }
        sort(gaps.begin(),gaps.end());
    }

    // Accumulate over actions, rather than multiplying partition masks.
    // Columns are already in tie order. Only a strict improvement replaces one.
    Offer solve(const string& state,const vector<unsigned char>& seen) {
        auto known=cache.find(state);
        if (known!=cache.end()) return known->second.next;
        ++solves;
        struct Best {
            int loss=2*N+1, action=0;
            void offer(int score,int j) {
                if (score<loss) {loss=score; action=j;}
            }
        } whole, left[D][N], right[D][N];
        for (int j=0; j<int(actions.size()); ++j) {
            const auto& a=actions[j];
            int total=0;
            Offer loss;
            for (int i=0; i<n; ++i) {
                const int p=a.first[i],q=a.second[i];
                loss[i]=(seen[p]==2) ? 1+(seen[q]==2) : 0;
                total+=loss[i];
            }
            whole.offer(total,j);
            if (whole.loss==0) break;
            for (int sensor=0; sensor<D; ++sensor) {
                int low=0;
                for (int k=1; k<n; ++k) {
                    low+=loss[permutation[sensor][k-1]];
                    left[sensor][k].offer(low,j);
                    right[sensor][k].offer(total-low,j);
                }
            }
        }
        Offer selected;
        selected.fill(whole.action);
        int minimum=whole.loss;
        if (minimum) {
            for (auto [imbalance,j,k]:gaps) {
                int cost=left[j][k].loss+right[j][k].loss;
                if (cost<minimum) {
                    minimum=cost;
                    for (int i=0; i<n; ++i)
                        selected[permutation[j][i]]=i<k ? left[j][k].action : right[j][k].action;
                }
            }
        }
        Offer out;
        out.fill(-1);
        for (int i=0; i<n; ++i) {
            const auto& a=actions[selected[i]];
            int p=a.first[i],q=a.second[i];
            if (seen[p]!=2) out[i]=p;
            else if (seen[q]!=2) out[i]=q;
        }
        cache.emplace(state,Compressed{out});
        return out;
    }

    int replay(const Weights& w,int axis,vector<int>& events) {
        Score amplitude=1;
        for (auto x:w) amplitude=max(amplitude,abs(x));
        vector<Score> origin(count),slope(count);
        for (int i=0; i<count; ++i) {
            const auto& xx=tests[i].x;
            for (int k=0; k<W; ++k) origin[i]+=SCALE*w[k]*xx[k];
            slope[i]=xx[axis]*amplitude;
        }
        vector<unsigned char> seen(count);
        string key((count+7)/8,0);
        int traces=0;
        for (int t=-EDGE;t<=EDGE;) {
            int hi=EDGE,paid=0;
            ++traces;
            fill(seen.begin(),seen.end(),0);
            fill(key.begin(),key.end(),0);
            Offer next=solve(key,seen);
            for (;;) {
                int best=-1;
                Score value=0;
                for (int i=0; i<n; ++i) {
                    int q=next[i];
                    if (q<0 || seen[q]) continue;
                    Score v=origin[q]+t*slope[q];
                    if (best<0 || v>value || (v==value && tests[q].rank<tests[best].rank)) {
                        value=v; best=q;
                    }
                }
                if (best<0) break;
                for (int i=0; i<n; ++i) {
                    int q=next[i];
                    if (q<0 || seen[q] || q==best) continue;
                    Score slack=value-origin[q]-t*slope[q]-(tests[q].rank<tests[best].rank);
                    check(slack>=0);
                    if (slope[q]>slope[best]) {
                        Score bound=t+slack/(slope[q]-slope[best]);
                        if (bound<hi) hi=int(bound);
                    }
                }
                // Only this experiment's response is now consumed.
                ++paid;
                seen[best]=1+tests[best].failure;
                if (seen[best]==2) {
                    key[best/8]=char(static_cast<unsigned char>(key[best/8])|(1U<<(best%8)));
                    next=solve(key,seen);
                }
            }
            check(paid>=n && paid<=count && t<=hi && hi<=EDGE);
            events[t+EDGE]+=paid;
            events[hi+EDGE+1]-=paid;
            t=hi+1;
        }
        return traces;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int steps,groups;
    cin>>steps>>groups;
    check(cin && steps>=1 && steps<=4 && groups>=1 && groups<=68);
    vector<Weights> weights(steps);
    for (auto& w:weights) for (auto& x:w) {
        cin>>x;
        // 2 * (16*16384+65536) * 10000 * 2^28 < 2^63 - 1.
        check(cin && x>=-(1LL<<28) && x<=(1LL<<28));
    }
    vector<vector<int>> changes(steps*W,vector<int>(2*EDGE+2,0));
    vector<int> traces(steps*W,0);
    int64_t solves=0;
    for (int k=0; k<groups; ++k) {
        int start;
        cin>>start;
        check(cin && start>=0 && start<steps);
        Episode ep;
        ep.read();
        for (int s=start; s<steps; ++s) {
            for (int j=1;j<W;++j) {
                traces[s*W+j]+=ep.replay(weights[s],j,changes[s*W+j]);
            }
        }
        solves+=ep.solves;
        if ((k+1)%4==0) cerr<<"replayed "<<k+1<<" groups, "<<solves<<" fits\n";
    }
    cin>>ws;
    check(cin.eof());
    cout<<solves<<"\n";
    for (int s=0;s<steps;++s) for (int j=1;j<W;++j) {
        const auto& ev=changes[s*W+j];
        int charge=0;
        cout<<s<<" "<<j<<" "<<traces[s*W+j];
        for (int i=0;i<=2*EDGE+1;++i) {
            if (!ev[i]) continue;
            charge+=ev[i];
            cout<<" "<<i-EDGE<<" "<<charge;
        }
        check(charge==0);
        cout<<"\n";
    }
}
