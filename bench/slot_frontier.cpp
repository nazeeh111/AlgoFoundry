// Minimum dyadic slot count with an entry cap. The answer gives the
// exponent of the tile volume, so even large slot bills need no wide type.
// Input per line: family radius entry_cap d weight_1 ... weight_d
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;

using Count = uint64_t;
constexpr int D = 9, N = 300;
using Row = array<Count, N+1>;
using Shape = array<int, D>;

void check(bool ok) {
    if (!ok) throw invalid_argument("invalid entry limit or grid");
}
int bits(int n) {
    int b=0;
    while ((1<<b) < n) ++b;
    return b;
}
Count quotient(Count n, int b) {
    if (!n) return 0;
    return b>=64 ? 1 : 1 + ((n-1)>>b);
}

struct Front {
    int d=0, n=0, low=0;
    bool mult=false;
    Count cap=0, best=0, nodes=0, cuts=0, leaves=0;
    Shape order{}, step{}, answer{}, maximum{};
    array<vector<int>,D> axis{};
    array<Row,D+1> suffix{};
    array<int,D+1> available{};
    int residual(int v, int cost) const {
        return mult ? v/cost : v-cost;
    }
    void read(const string& kind) {
        int64_t limit=0;
        cin >> n >> limit >> d;
        check(cin && n>1 && n<=N && d>=1 && d<=D && limit>0);
        cap=Count(limit);
        mult=kind=="cross";
        low=mult ? 1 : 0;
        check(mult || kind=="rotor" || kind=="ball" || kind=="line");
        Shape w{};
        for (int i=0; i<d; ++i) {
            cin >> w[i];
            check(cin && w[i]>=1 && w[i]<=n);
            for (int j=0;;++j) {
                const int t=mult ? 1+w[i]*j : kind=="rotor" ? w[i]*j*(j+1)/2 :
                            kind=="ball" ? w[i]*j*j : w[i]*j;
                if (t>n) break;
                axis[i].push_back(t);
            }
            maximum[i]=bits(int(axis[i].size()));
        }
        iota(order.begin(), order.end(), 0);
        stable_sort(order.begin(), order.begin()+d, [&](int i,int j){return w[i]>w[j];});
        for (int v=low;v<=n;++v) suffix[d][v]=1;
        for (int k=d-1;k>=0;--k) {
            const int i=order[k];
            available[k]=available[k+1]+maximum[i];
            for (int v=low;v<=n;++v)
                for (int cost: axis[i]) {
                    int u=residual(v,cost);
                    if (u<low) break;
                    suffix[k][v]+=suffix[k+1][u];
                }
        }
    }
    void search(int k, int b, const Row& prefix) {
        ++nodes;
        Count lower=0;
        for (int v=low;v<=n;++v) if (prefix[v])
            lower+=prefix[v]*quotient(suffix[k][v],b);
        if (lower>best) {++cuts; return;}
        // With one axis left, its allowable points form an interval.
        // With no bits left, every point has its own suffix tile.
        if (k==d-1 || b==0) {
            for (int j=k;j<d;++j) step[order[j]]=1;
            step[order[k]]=1<<b;
            ++leaves;
            if (lower<best || !answer[0] || step<answer) {
                best=lower;
                answer=step;
            }
            return;
        }
        const int i=order[k];
        for (int j=max(0,b-available[k+1]);j<=min(maximum[i],b);++j) {
            step[i]=1<<j;
            Row next{};
            for (int v=low;v<=n;++v) if (prefix[v]) {
                for (int x=0;x<int(axis[i].size());x+=step[i]) {
                    int u=residual(v,axis[i][x]);
                    if (u<low) break;
                    next[u]+=prefix[v];
                }
            }
            search(k+1,b-j,next);
        }
    }
    void solve() {
        Row prefix{};
        prefix[n]=1;
        const Count size=suffix[0][n];
        int start=0;
        while (quotient(size,start)>cap) ++start;
        int first=-1, level=-1;
        Shape selected{};
        Count entries=0;
        for (int b=start;b<=available[0];++b) {
            // The first qualifying volume minimizes slots. Larger volumes
            // can tie it only by halving the remaining directory exactly.
            if (first>=0 && (entries&1)) break;
            best=first<0 ? cap : entries/2;
            answer.fill(0);
            search(0,b,prefix);
            if (!answer[0]) {
                if (first>=0) break;
                continue;
            }
            if (first<0) first=b;
            else if (best!=entries/2) throw logic_error("slot monotonicity");
            selected=answer;
            level=b;
            entries=best;
        }
        if (first<0) throw logic_error("one tile must be feasible");
        cout<<size<<" "<<level<<" "<<entries;
        for (int i=0;i<d;++i) cout<<" "<<selected[i];
        cout<<" "<<start<<" "<<first<<" "<<nodes<<" "<<cuts<<" "<<leaves<<"\n";
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    try {
        int solved=0;
        string name;
        while (cin>>name) {
            Front f;
            f.read(name);
            f.solve();
            ++solved;
        }
        check(cin.eof() && solved>0);
    } catch(const exception& e) {
        cerr<<e.what()<<"\n";
        return 2;
    }
}
