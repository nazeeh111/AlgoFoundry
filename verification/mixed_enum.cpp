// Full independent calculation, with exact coefficient histograms and no symmetry assumptions.
#include <array>
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <limits>
#include <string>
#include <stdexcept>
#include <vector>
#include <tuple>

using namespace std;
using I=uint64_t;
using Shape=vector<int>;
void check(bool v) { if(!v)throw invalid_argument("malformed layout"); }
struct Model {
    string kind;
    int n=0,d=0;
    bool mult;
    I space=0,points=0;
    Shape w,lengths,order,tile;
    // terms[i][x] is the cost of original index x along axis i.
    vector<Shape> terms;
    vector<Shape> positions;
    I calls=0;
    vector<I> hist;
    tuple<I,I,Shape> best;
    I count() {
        ++calls;
        array<I,301> states{},next;
        states[int(mult)]=1;
        for(int i=0;i<d;i++){
            fill_n(next.begin(),n+1,0);
            int extent=lengths[i];
            for(int z=int(mult);z<=n;++z)if(states[z]){
                for(int t=0;t<extent;t+=tile[i]){
                    int lev=mult?z*terms[i][t]:z+terms[i][t];
                    if(lev>n)break;
                    check(numeric_limits<I>::max()-next[lev]>=states[z]);
                    next[lev]+=states[z];
                }
            }
            copy_n(next.begin(),n+1,states.begin());
        }
        I total=0;
        for(int i=int(mult);i<=n;i++){check(total<=numeric_limits<I>::max()-states[i]);total+=states[i];}
        return total;
    }
    void read(){
        int64_t budget=0;
        cin>>n>>budget>>d;
        check(cin && budget>0);
        space=I(budget);
        check(cin && n>=2 && n<=300 && d>=1 && d<=9);
        mult=kind=="cross";
        check(mult || kind=="rotor" || kind=="ball" || kind=="line");
        for(int i=0;i<d;i++) {
            int v;cin>>v;check(cin && v>=1 && v<=n);
            w.push_back(v);
            terms.emplace_back();
            for(int j=0;;++j){
                int c=mult?1+v*j:kind=="rotor"?v*(j*(j+1)/2):kind=="ball"?v*j*j:v*j;
                if(c>n)break;
                terms[i].push_back(c);
            }
            lengths.push_back(int(terms[i].size()));
            order.push_back(i);
        }
        tile.assign(d,1);
        points=count();
        check(points && points<=space);
        best=make_tuple(points,points,tile);
        hist.assign(1<<d,0);
        hist[0]=1;
    }
    // Test one non-unit side at a time. Every individual side of a
    // feasible tile must be feasible with all the other sides reset.
    void singles(){
        positions.resize(d);
        for(int i=0;i<d;i++){
            for(int j=2;j<=lengths[i];j++){
                tile[i]=j;
                I entries=count();
                if(entries<=space/j){
                    best=min(best,make_tuple(entries,entries*j,tile));
                    positions[i].push_back(j);
                    ++hist[1<<i];
                }
            }
            tile[i]=1;
        }
        sort(order.begin(),order.end(),[&](int i,int j){
            return make_pair(positions[i].size(),i)<make_pair(positions[j].size(),j);});
    }
    // Each vector of sides has a unique ordered list of non-unit axes.
    // Later choices always coarsen a previously unit-spaced coordinate.
    void enumerate(int rank,int mask,I volume){
        for(int s=rank;s<d;s++){
            int i=order[s];
            for(int j:positions[i]){
                if(volume>space/j)break;
                tile[i]=j;
                int next=mask|(1<<i);
                if(mask){
                    I e=count();
                    if(e>space/(volume*j))continue; // another length can still fit
                    ++hist[next];
                    best=min(best,make_tuple(e,e*volume*j,tile));
                }
                enumerate(s+1,next,volume*j);
            }
            tile[i]=1;
        }
    }
    void solve(){
        read();
        singles();
        enumerate(0,0,1);
        cout<<points<<" "<<get<0>(best)<<" "<<get<1>(best);
        for(auto side:get<2>(best))cout<<" "<<side;
        cout<<" "<<calls<<" "<<accumulate(hist.begin(),hist.end(),I(0));
        for(int i=0;i<int(hist.size());i++)if(hist[i])cout<<" "<<i<<":"<<hist[i];
        cout<<endl;
    }
};
int main(){
    string mode;
    unsigned solved=0;
    try {
        while(cin>>mode){
            Model m;
            m.kind=mode;
            m.solve();
            ++solved;
        }
        check(cin.eof() && solved>0);
    } catch(const exception& x){
        cerr<<x.what()<<"\n";
        return 2;
    }
}
